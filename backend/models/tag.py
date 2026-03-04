"""
标签数据模型
"""
from datetime import datetime
from typing import Optional, List, TYPE_CHECKING
from sqlalchemy import String, DateTime, Table, Column, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from backend.database import Base

if TYPE_CHECKING:
    from backend.models.template import Template

# 模板-标签关联表（多对多）
template_tags = Table(
    'template_tags',
    Base.metadata,
    Column('template_id', String(36), ForeignKey('templates.id', ondelete='CASCADE'), primary_key=True),
    Column('tag_id', String(36), ForeignKey('tags.id', ondelete='CASCADE'), primary_key=True),
    Column('created_at', DateTime, server_default=func.now())
)


class Tag(Base):
    """标签表"""
    __tablename__ = "tags"
    
    # 主键
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    
    # 标签信息
    name: Mapped[str] = mapped_column(String(50), nullable=False, unique=True, comment="标签名称")
    color: Mapped[Optional[str]] = mapped_column(String(20), nullable=True, comment="标签颜色(可选)")
    
    # 模板关系（多对多）
    templates: Mapped[List["Template"]] = relationship(
        "Template",
        secondary="template_tags",
        back_populates="tag_list",
        lazy="selectin"
    )
    
    # 时间戳
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), comment="创建时间")
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now(), comment="更新时间")
    
    def to_dict(self):
        """转换为字典"""
        return {
            'id': self.id,
            'name': self.name,
            'color': self.color,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
