"""
任务数据模型
"""
from datetime import datetime
from typing import Optional
from sqlalchemy import String, Text, DateTime, Integer, ForeignKey, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
import enum

from backend.database import Base


class TaskStatus(str, enum.Enum):
    """任务状态枚举"""
    PENDING = "pending"          # 等待中
    PROCESSING = "processing"    # 处理中
    COMPLETED = "completed"      # 已完成
    FAILED = "failed"           # 失败
    CANCELLED = "cancelled"      # 已取消


class Task(Base):
    """生成任务表"""
    __tablename__ = "tasks"
    
    # 主键
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    
    # 关联模板
    template_id: Mapped[str] = mapped_column(
        String(36), 
        ForeignKey("templates.id"),
        nullable=False,
        comment="关联的模板ID"
    )
    
    # 任务状态
    status: Mapped[str] = mapped_column(
        String(20), 
        default=TaskStatus.PENDING.value,
        comment="任务状态"
    )
    progress: Mapped[int] = mapped_column(
        Integer, 
        default=0,
        comment="进度百分比 0-100"
    )
    current_step: Mapped[Optional[str]] = mapped_column(
        String(200), 
        nullable=True,
        comment="当前步骤描述"
    )
    
    # 输入
    input_image: Mapped[str] = mapped_column(
        String(500), 
        nullable=False,
        comment="用户上传的产品图路径"
    )
    
    # 用户输入数据（FlowForge 工作流变量）
    user_inputs: Mapped[Optional[dict]] = mapped_column(
        JSON,
        nullable=True,
        comment="用户输入的变量数据（JSON 格式）"
    )
    
    # 中间产物
    generated_image: Mapped[Optional[str]] = mapped_column(
        String(500), 
        nullable=True,
        comment="生成的图片路径"
    )
    
    # 输出
    output_video: Mapped[Optional[str]] = mapped_column(
        String(500), 
        nullable=True,
        comment="生成的视频路径"
    )
    
    # 错误信息
    error_message: Mapped[Optional[str]] = mapped_column(
        Text, 
        nullable=True,
        comment="错误信息"
    )
    
    # 执行详情 (JSON格式，存储每个步骤的执行结果)
    execution_log: Mapped[Optional[str]] = mapped_column(
        Text, 
        nullable=True,
        comment="执行日志JSON"
    )
    
    # API 调用信息
    image_api_task_id: Mapped[Optional[str]] = mapped_column(
        String(100), 
        nullable=True,
        comment="图像API任务ID"
    )
    video_api_task_id: Mapped[Optional[str]] = mapped_column(
        String(100), 
        nullable=True,
        comment="视频API任务ID"
    )
    
    # 时间戳
    created_at: Mapped[datetime] = mapped_column(
        DateTime, 
        server_default=func.now(),
        comment="创建时间"
    )
    started_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime, 
        nullable=True,
        comment="开始处理时间"
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime, 
        nullable=True,
        comment="完成时间"
    )
    
    def __repr__(self):
        return f"<Task(id={self.id}, status={self.status})>"
