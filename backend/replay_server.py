import asyncio
import websockets
import json
import aiofiles
from datetime import datetime
import uvicorn
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
import logging
from typing import Set, Dict, List
import os
from pathlib import Path

# Import AI Controller
from src.ai_controller import AIController, AIControllerRunner

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class WebSocketManager:
    def __init__(self):
        self.active_connections: Set[WebSocket] = set()
        self.ai_controller = AIController()
        self.ai_runner = AIControllerRunner(self.ai_controller)
        
        # Add websocket callback to AI runner
        self.ai_runner.add_websocket_callback(self.broadcast_ai_message)
        
    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.add(websocket)
        logger.info(f"🔌 Client connected. Total connections: {len(self.active_connections)}")
        
        # Send initial system status
        status = self.ai_controller.get_system_status()
        await self.send_to_client(websocket, {
            'type': 'SYSTEM_STATUS',
            'data': status
        })

    def disconnect(self, websocket: WebSocket):
        self.active_connections.discard(websocket)
        logger.info(f"🔌 Client disconnected. Total connections: {len(self.active_connections)}")

    async def send_to_client(self, websocket: WebSocket, message: dict):
        try:
            await websocket.send_text(json.dumps(message))
        except Exception as e:
            logger.error(f"❌ Error sending message to client: {e}")
            self.disconnect(websocket)

    async def broadcast(self, message: dict):
        if self.active_connections:
            disconnected = set()
            for connection in self.active_connections:
                try:
                    await connection.send_text(json.dumps(message))
                except Exception as e:
                    logger.error(f"❌ Error broadcasting to client: {e}")
                    disconnected.add(connection)
            
            # Remove disconnected clients
            for conn in disconnected:
                self.active_connections.discard(conn)

    async def broadcast_ai_message(self, message: dict):
        """Callback for AI Controller to broadcast messages"""
        await self.broadcast(message)

    async def handle_client_message(self, websocket: WebSocket, message: dict):
        """Handle messages from frontend clients"""
        message_type = message.get('type')
        
        try:
            if message_type == 'RECOMMENDATION_RESPONSE':
                # Handle recommendation acceptance/rejection
                response = await self.ai_controller.handle_recommendation_response(message.get('data', {}))
                await self.send_to_client(websocket, {
                    'type': 'RECOMMENDATION_RESPONSE_ACK',
                    'data': response
                })
                
                # Broadcast response to all clients
                await self.broadcast({
                    'type': 'RECOMMENDATION_STATUS_UPDATE',
                    'data': response
                })
                
            elif message_type == 'REQUEST_SYSTEM_STATUS':
                status = self.ai_controller.get_system_status()
                await self.send_to_client(websocket, {
                    'type': 'SYSTEM_STATUS',
                    'data': status
                })
                
            elif message_type == 'EMERGENCY_OVERRIDE':
                data = message.get('data', {})
                train_id = data.get('train_id')
                action = data.get('action')
                reason = data.get('reason', 'Manual override')
                
                if train_id and action:
                    override_result = await self.ai_controller.emergency_override(train_id, action, reason)
                    await self.broadcast({
                        'type': 'EMERGENCY_OVERRIDE',
                        'data': override_result
                    })
                
            elif message_type == 'REQUEST_ACTIVE_RECOMMENDATIONS':
                recommendations = list(self.ai_controller.active_recommendations.values())
                await self.send_to_client(websocket, {
                    'type': 'ACTIVE_RECOMMENDATIONS',
                    'data': {'recommendations': recommendations}
                })
            
            else:
                await self.send_to_client(websocket, {
                    'type': 'ERROR',
                    'data': {'message': f'Unknown message type: {message_type}'}
                })
                
        except Exception as e:
            logger.error(f"❌ Error handling client message: {e}")
            await self.send_to_client(websocket, {
                'type': 'ERROR',
                'data': {'message': str(e)}
            })

class TrainEventStreamer:
    def __init__(self, websocket_manager: WebSocketManager, events_file: str = "data/outputs/live_feed.jsonl"):
        self.websocket_manager = websocket_manager
        self.events_file = events_file
        self.streaming = False
        self.stream_delay = 0.5  # seconds between events
        
    async def start_streaming(self):
        """Start streaming train events from the simulation file"""
        if not Path(self.events_file).exists():
            logger.error(f"❌ Events file not found: {self.events_file}")
            return
        
        self.streaming = True
        logger.info(f"🚂 Starting train event streaming from {self.events_file}")
        
        try:
            async with aiofiles.open(self.events_file, 'r') as f:
                event_count = 0
                async for line in f:
                    if not self.streaming:
                        break
                    
                    line = line.strip()
                    if line:
                        try:
                            event = json.loads(line)
                            
                            # Update current timestamp to make it real-time
                            event['stream_timestamp'] = datetime.now().isoformat()
                            
                            # Send to AI controller for processing
                            ai_response = await self.websocket_manager.ai_controller.process_train_event(event)
                            
                            # Broadcast train event to all connected clients
                            await self.websocket_manager.broadcast({
                                'type': 'TRAIN_EVENT',
                                'data': event
                            })
                            
                            # Send AI response if there are immediate actions
                            if ai_response.get('immediate_actions'):
                                await self.websocket_manager.broadcast({
                                    'type': 'AI_IMMEDIATE_ACTIONS',
                                    'data': ai_response
                                })
                            
                            event_count += 1
                            if event_count % 100 == 0:
                                logger.info(f"📊 Streamed {event_count} events")
                            
                            await asyncio.sleep(self.stream_delay)
                            
                        except json.JSONDecodeError as e:
                            logger.error(f"❌ Invalid JSON in events file: {e}")
                            continue
                        except Exception as e:
                            logger.error(f"❌ Error processing event: {e}")
                            continue
        
        except Exception as e:
            logger.error(f"❌ Error streaming events: {e}")
        finally:
            self.streaming = False
            logger.info(f"🛑 Event streaming stopped. Total events streamed: {event_count}")

    def stop_streaming(self):
        """Stop event streaming"""
        self.streaming = False

# FastAPI application
app = FastAPI(title="Railway Traffic Control API", version="1.0.0")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global WebSocket manager
websocket_manager = WebSocketManager()
event_streamer = TrainEventStreamer(websocket_manager)

@app.on_event("startup")
async def startup_event():
    """Start background tasks"""
    logger.info("🚀 Starting Railway Traffic Control Server")
    
    # Start AI controller background tasks
    asyncio.create_task(websocket_manager.ai_runner.start_background_tasks())
    
    # Start event streaming (with a small delay to allow connections)
    async def delayed_start():
        await asyncio.sleep(2)
        await event_streamer.start_streaming()
    
    asyncio.create_task(delayed_start())

@app.on_event("shutdown")
async def shutdown_event():
    """Stop background tasks"""
    logger.info("🛑 Shutting down Railway Traffic Control Server")
    websocket_manager.ai_runner.stop()
    event_streamer.stop_streaming()

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """Main WebSocket endpoint for real-time communication"""
    await websocket_manager.connect(websocket)
    
    try:
        while True:
            # Receive message from client
            data = await websocket.receive_text()
            
            try:
                message = json.loads(data)
                await websocket_manager.handle_client_message(websocket, message)
            except json.JSONDecodeError:
                await websocket.send_text(json.dumps({
                    'type': 'ERROR',
                    'data': {'message': 'Invalid JSON message'}
                }))
            except Exception as e:
                logger.error(f"❌ Error handling websocket message: {e}")
                await websocket.send_text(json.dumps({
                    'type': 'ERROR',
                    'data': {'message': str(e)}
                }))
                
    except WebSocketDisconnect:
        websocket_manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"❌ WebSocket error: {e}")
        websocket_manager.disconnect(websocket)

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "🚂 Railway Traffic Control System API",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "websocket": "/ws",
            "health": "/health",
            "system_status": "/status"
        }
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "active_connections": len(websocket_manager.active_connections),
        "streaming": event_streamer.streaming
    }

@app.get("/status")
async def system_status():
    """Get current system status"""
    ai_status = websocket_manager.ai_controller.get_system_status()
    return {
        "system": ai_status,
        "websocket": {
            "active_connections": len(websocket_manager.active_connections),
            "streaming_active": event_streamer.streaming
        },
        "timestamp": datetime.now().isoformat()
    }

@app.post("/control/start-streaming")
async def start_streaming():
    """Manual start streaming endpoint"""
    if not event_streamer.streaming:
        asyncio.create_task(event_streamer.start_streaming())
        return {"message": "Streaming started", "status": "success"}
    else:
        return {"message": "Streaming already active", "status": "info"}

@app.post("/control/stop-streaming")
async def stop_streaming():
    """Manual stop streaming endpoint"""
    event_streamer.stop_streaming()
    return {"message": "Streaming stopped", "status": "success"}

@app.get("/recommendations")
async def get_active_recommendations():
    """Get all active AI recommendations"""
    recommendations = list(websocket_manager.ai_controller.active_recommendations.values())
    return {
        "recommendations": recommendations,
        "count": len(recommendations),
        "timestamp": datetime.now().isoformat()
    }

if __name__ == "__main__":
    # Run the server
    uvicorn.run(
        "replay_server:app",
        host="0.0.0.0",
        port=8000,
        log_level="info",
        reload=False  # Set to True for development
    )
