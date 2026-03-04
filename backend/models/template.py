"""
模板数据模型
"""
from datetime import datetime
from typing import Optional, List
from sqlalchemy import String, Text, DateTime, Enum as SQLEnum, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
import enum

from backend.database import Base


class TemplateType(str, enum.Enum):
    """模板类型枚举"""
    FIRST_FRAME = "first_frame"  # 首帧生成
    FIRST_LAST_FRAME = "first_last_frame"  # 首尾帧生成


class FixedFramePosition(str, enum.Enum):
    """固定帧位置枚举"""
    FIRST = "first"  # 首帧固定
    LAST = "last"    # 尾帧固定


class Template(Base):
    """爆款模板表"""
    __tablename__ = "templates"
    
    # 主键
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    
    # 基本信息
    name: Mapped[str] = mapped_column(String(100), nullable=False, comment="模板名称")
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True, comment="模板描述")
    thumbnail: Mapped[Optional[str]] = mapped_column(String(500), nullable=True, comment="缩略图路径")
    preview_video: Mapped[Optional[str]] = mapped_column(String(500), nullable=True, comment="预览视频路径")
    
    # 模板类型配置
    template_type: Mapped[str] = mapped_column(
        String(50), 
        default=TemplateType.FIRST_FRAME.value,
        comment="模板类型: first_frame/first_last_frame"
    )
    
    # 固定帧配置 (用于首尾帧生成) - 保留用于向后兼容
    fixed_frame_url: Mapped[Optional[str]] = mapped_column(
        String(500), 
        nullable=True, 
        comment="固定帧图片路径(已弃用，使用first/last_frame_fixed_url)"
    )
    fixed_frame_position: Mapped[Optional[str]] = mapped_column(
        String(20), 
        nullable=True,
        comment="固定帧位置: first/last"
    )
    
    # 首帧配置
    first_frame_reference_url: Mapped[Optional[str]] = mapped_column(
        String(500),
        nullable=True,
        comment="首帧参考图路径"
    )
    first_frame_system_prompt: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="首帧系统提示词（用于指导LLM生成图像提示词）"
    )
    first_frame_fixed_url: Mapped[Optional[str]] = mapped_column(
        String(500),
        nullable=True,
        comment="首帧固定图片路径"
    )
    
    # 尾帧配置
    last_frame_reference_url: Mapped[Optional[str]] = mapped_column(
        String(500),
        nullable=True,
        comment="尾帧参考图路径"
    )
    last_frame_system_prompt: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="尾帧系统提示词（用于指导LLM生成图像提示词）"
    )
    last_frame_fixed_url: Mapped[Optional[str]] = mapped_column(
        String(500),
        nullable=True,
        comment="尾帧固定图片路径"
    )
    last_frame_image_prompt: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="尾帧图像生成提示词（默认）"
    )
    
    # 提示词配置
    image_prompt: Mapped[str] = mapped_column(
        Text, 
        nullable=False, 
        comment="图像生成提示词模板"
    )
    video_prompt: Mapped[str] = mapped_column(
        Text, 
        nullable=False, 
        comment="视频生成提示词模板"
    )
    
    # 图像生成参数配置
    image_aspect_ratio: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
        default="9:16",
        comment="图像宽高比: 1:1, 2:3, 3:2, 3:4, 4:3, 4:5, 5:4, 9:16, 16:9, 21:9"
    )
    image_size: Mapped[Optional[str]] = mapped_column(
        String(10),
        nullable=True,
        default="2K",
        comment="图像质量: 1K, 2K, 4K (仅 nano-banana-2 支持)"
    )
    image_response_format: Mapped[Optional[str]] = mapped_column(
        String(20),
        nullable=True,
        default="url",
        comment="返回格式: url, b64_json"
    )
    
    # 分类和标签
    category: Mapped[Optional[str]] = mapped_column(
        String(50), 
        nullable=True, 
        comment="分类"
    )
    tags: Mapped[Optional[str]] = mapped_column(
        String(200), 
        nullable=True, 
        comment="标签，逗号分隔"
    )
    
    # 状态
    is_active: Mapped[bool] = mapped_column(default=True, comment="是否启用")
    sort_order: Mapped[int] = mapped_column(default=0, comment="排序顺序")
    
    # FlowForge 工作流配置
    workflow_config: Mapped[Optional[dict]] = mapped_column(
        JSON,
        nullable=True,
        comment="FlowForge 工作流配置 (JSON 格式，包含 inputs, nodes 等)"
    )
    
    # 统计
    use_count: Mapped[int] = mapped_column(default=0, comment="使用次数")
    
    # 标签关系（多对多）
    tag_list: Mapped[List["Tag"]] = relationship(
        "Tag",
        secondary="template_tags",
        back_populates="templates",
        lazy="selectin"
    )
    
    # 时间戳
    created_at: Mapped[datetime] = mapped_column(
        DateTime, 
        server_default=func.now(),
        comment="创建时间"
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, 
        server_default=func.now(), 
        onupdate=func.now(),
        comment="更新时间"
    )
    
    def __repr__(self):
        return f"<Template(id={self.id}, name={self.name})>"
