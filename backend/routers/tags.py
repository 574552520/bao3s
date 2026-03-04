"""
标签管理路由
"""
import uuid
from typing import List, Optional
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel

from backend.database import get_db
from backend.models.tag import Tag

router = APIRouter(prefix="/admin/tags", tags=["标签管理"])


class TagCreate(BaseModel):
    """创建标签请求"""
    name: str
    color: Optional[str] = None


class TagUpdate(BaseModel):
    """更新标签请求"""
    name: Optional[str] = None
    color: Optional[str] = None


class TagResponse(BaseModel):
    """标签响应"""
    id: str
    name: str
    color: Optional[str] = None
    created_at: str
    updated_at: str


@router.get("", response_model=List[TagResponse])
async def get_tags(db: AsyncSession = Depends(get_db)):
    """获取所有标签"""
    query = select(Tag).order_by(Tag.name)
    result = await db.execute(query)
    tags = result.scalars().all()
    return [tag.to_dict() for tag in tags]


@router.post("", response_model=TagResponse)
async def create_tag(tag_data: TagCreate, db: AsyncSession = Depends(get_db)):
    """创建标签"""
    # 检查标签名是否已存在
    query = select(Tag).where(Tag.name == tag_data.name)
    result = await db.execute(query)
    existing = result.scalar_one_or_none()
    
    if existing:
        raise HTTPException(status_code=400, detail=f"标签 '{tag_data.name}' 已存在")
    
    # 创建新标签
    tag = Tag(
        id=str(uuid.uuid4()),
        name=tag_data.name,
        color=tag_data.color
    )
    db.add(tag)
    await db.commit()
    await db.refresh(tag)
    
    return tag.to_dict()


@router.put("/{tag_id}", response_model=TagResponse)
async def update_tag(tag_id: str, tag_data: TagUpdate, db: AsyncSession = Depends(get_db)):
    """更新标签"""
    query = select(Tag).where(Tag.id == tag_id)
    result = await db.execute(query)
    tag = result.scalar_one_or_none()
    
    if not tag:
        raise HTTPException(status_code=404, detail="标签不存在")
    
    # 如果更新名称，检查是否重复
    if tag_data.name and tag_data.name != tag.name:
        query = select(Tag).where(Tag.name == tag_data.name)
        result = await db.execute(query)
        existing = result.scalar_one_or_none()
        
        if existing:
            raise HTTPException(status_code=400, detail=f"标签 '{tag_data.name}' 已存在")
        tag.name = tag_data.name
    
    if tag_data.color is not None:
        tag.color = tag_data.color
    
    await db.commit()
    await db.refresh(tag)
    
    return tag.to_dict()


@router.delete("/{tag_id}")
async def delete_tag(tag_id: str, db: AsyncSession = Depends(get_db)):
    """删除标签"""
    query = select(Tag).where(Tag.id == tag_id)
    result = await db.execute(query)
    tag = result.scalar_one_or_none()
    
    if not tag:
        raise HTTPException(status_code=404, detail="标签不存在")
    
    await db.delete(tag)
    await db.commit()
    
    return {"message": "标签已删除"}
