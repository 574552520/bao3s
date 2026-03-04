"""
WebSocket 进度推送管理
"""
import json
import asyncio
from typing import Dict, Set, Optional, Any
from fastapi import WebSocket, WebSocketDisconnect
from backend.services.generator import GeneratorService


class WebSocketManager:
    """WebSocket 连接管理器"""
    
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
            
        # 存储活跃的 WebSocket 连接
        # 结构: {task_id: [websocket1, websocket2, ...]}
        self._connections: Dict[str, Set[WebSocket]] = {}
        
        # 全局连接（接收所有任务更新）
        self._global_connections: Set[WebSocket] = set()
        
        # 同步连接（接收模板/数据同步事件）
        self._sync_connections: Set[WebSocket] = set()
        
        # 协同编辑连接（模板编辑实时同步）
        # 结构: {template_id: {websocket: user_info}}
        self._collab_rooms: Dict[str, Dict[WebSocket, Dict[str, Any]]] = {}
        
        self._initialized = True
    
    async def connect(self, websocket: WebSocket, task_id: Optional[str] = None):
        """
        接受 WebSocket 连接
        
        Args:
            websocket: WebSocket 连接
            task_id: 可选，订阅特定任务的进度
        """
        await websocket.accept()
        
        if task_id:
            # 订阅特定任务
            if task_id not in self._connections:
                self._connections[task_id] = set()
            self._connections[task_id].add(websocket)
            
            # 注册到生成器的回调
            generator = GeneratorService()
            generator.register_progress_callback(
                task_id,
                lambda data: self._broadcast_to_task(task_id, data)
            )
        else:
            # 全局订阅
            self._global_connections.add(websocket)
    
    async def connect_sync(self, websocket: WebSocket):
        """接受同步 WebSocket 连接（用于模板实时同步）"""
        await websocket.accept()
        self._sync_connections.add(websocket)
    
    def disconnect_sync(self, websocket: WebSocket):
        """断开同步 WebSocket 连接"""
        self._sync_connections.discard(websocket)
    
    def disconnect(self, websocket: WebSocket, task_id: Optional[str] = None):
        """断开 WebSocket 连接"""
        if task_id and task_id in self._connections:
            self._connections[task_id].discard(websocket)
            
            # 如果没有更多连接，取消注册回调
            if not self._connections[task_id]:
                del self._connections[task_id]
                generator = GeneratorService()
                generator.unregister_progress_callback(task_id)
        else:
            self._global_connections.discard(websocket)
    
    async def _broadcast_to_task(self, task_id: str, data: Dict[str, Any]):
        """向订阅了特定任务的连接广播消息"""
        message = json.dumps(data, ensure_ascii=False, default=str)
        
        # 发送给订阅该任务的连接
        if task_id in self._connections:
            dead_connections = set()
            for websocket in self._connections[task_id]:
                try:
                    await websocket.send_text(message)
                except Exception:
                    dead_connections.add(websocket)
            
            # 清理断开的连接
            for ws in dead_connections:
                self._connections[task_id].discard(ws)
        
        # 同时发送给全局连接
        await self._broadcast_global(data)
    
    async def _broadcast_global(self, data: Dict[str, Any]):
        """向所有全局连接广播消息"""
        message = json.dumps(data, ensure_ascii=False, default=str)
        
        dead_connections = set()
        for websocket in self._global_connections:
            try:
                await websocket.send_text(message)
            except Exception:
                dead_connections.add(websocket)
        
        # 清理断开的连接
        for ws in dead_connections:
            self._global_connections.discard(ws)
    
    async def broadcast_sync_event(self, event_type: str, data: Optional[Dict[str, Any]] = None):
        """
        广播同步事件给所有同步连接
        
        Args:
            event_type: 事件类型 (template_created, template_updated, template_deleted, task_updated)
            data: 事件数据
        """
        message = json.dumps({
            "type": "sync",
            "event": event_type,
            "data": data or {}
        }, ensure_ascii=False, default=str)
        
        dead_connections = set()
        for websocket in self._sync_connections:
            try:
                await websocket.send_text(message)
            except Exception:
                dead_connections.add(websocket)
        
        # 清理断开的连接
        for ws in dead_connections:
            self._sync_connections.discard(ws)
    
    def broadcast_sync_event_sync(self, event_type: str, data: Optional[Dict[str, Any]] = None):
        """同步版本的广播事件（在非异步上下文中使用）"""
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                asyncio.create_task(self.broadcast_sync_event(event_type, data))
            else:
                loop.run_until_complete(self.broadcast_sync_event(event_type, data))
        except RuntimeError:
            # 没有事件循环，创建一个新的
            asyncio.run(self.broadcast_sync_event(event_type, data))
    
    async def send_personal(self, websocket: WebSocket, data: Dict[str, Any]):
        """发送个人消息"""
        message = json.dumps(data, ensure_ascii=False, default=str)
        try:
            await websocket.send_text(message)
        except Exception:
            pass
    
    # ============== 协同编辑功能 ==============
    
    async def connect_collab(self, websocket: WebSocket, template_id: str, user_info: Optional[Dict[str, Any]] = None):
        """
        连接到协同编辑房间
        
        Args:
            websocket: WebSocket 连接
            template_id: 模板ID
            user_info: 用户信息 (ip, 昵称等)
        """
        await websocket.accept()
        
        if template_id not in self._collab_rooms:
            self._collab_rooms[template_id] = {}
        
        # 记录用户信息
        self._collab_rooms[template_id][websocket] = user_info or {}
        
        # 通知其他用户有新人加入
        await self.broadcast_collab_event(
            template_id, 
            "user_joined", 
            {
                "user": user_info,
                "online_count": len(self._collab_rooms[template_id])
            },
            exclude_ws=websocket
        )
        
        # 发送当前在线用户列表给新加入者
        await self.send_personal(websocket, {
            "type": "collab",
            "event": "user_list",
            "data": {
                "users": list(self._collab_rooms[template_id].values()),
                "online_count": len(self._collab_rooms[template_id])
            }
        })
    
    def disconnect_collab(self, websocket: WebSocket, template_id: str):
        """断开协同编辑连接"""
        if template_id in self._collab_rooms:
            user_info = self._collab_rooms[template_id].pop(websocket, None)
            
            # 通知其他用户有人离开
            asyncio.create_task(self.broadcast_collab_event(
                template_id,
                "user_left",
                {
                    "user": user_info,
                    "online_count": len(self._collab_rooms[template_id])
                }
            ))
            
            # 如果房间空了，删除房间
            if not self._collab_rooms[template_id]:
                del self._collab_rooms[template_id]
    
    async def broadcast_collab_event(
        self, 
        template_id: str, 
        event_type: str, 
        data: Optional[Dict[str, Any]] = None,
        exclude_ws: Optional[WebSocket] = None
    ):
        """
        广播协同编辑事件给同一房间的所有用户
        
        Args:
            template_id: 模板ID
            event_type: 事件类型 (user_joined, user_left, workflow_updated, cursor_moved)
            data: 事件数据
            exclude_ws: 排除的WebSocket连接（通常是发送者自己）
        """
        if template_id not in self._collab_rooms:
            return
        
        message = json.dumps({
            "type": "collab",
            "event": event_type,
            "data": data or {}
        }, ensure_ascii=False, default=str)
        
        dead_connections = set()
        for websocket in self._collab_rooms[template_id].keys():
            if websocket == exclude_ws:
                continue
            try:
                await websocket.send_text(message)
            except Exception:
                dead_connections.add(websocket)
        
        # 清理断开的连接
        for ws in dead_connections:
            self.disconnect_collab(ws, template_id)
    
    def get_online_users(self, template_id: str) -> int:
        """获取模板的在线用户数"""
        return len(self._collab_rooms.get(template_id, {}))


# 创建全局实例
ws_manager = WebSocketManager()
