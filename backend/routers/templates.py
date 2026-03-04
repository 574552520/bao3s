"""
模板相关 API 路由 - 用户端
"""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from backend.database import get_db
from backend.models.template import Template
from backend.schemas import TemplateResponse, TemplateListResponse

router = APIRouter(prefix="/templates", tags=["模板"])


@router.get("", response_model=TemplateListResponse, summary="获取模板列表")
async def get_templates(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    category: Optional[str] = Query(None, description="按分类筛选"),
    tag: Optional[str] = Query(None, description="按标签筛选"),
    search: Optional[str] = Query(None, description="搜索关键词"),
    db: AsyncSession = Depends(get_db)
):
    """
    获取爆款模板列表（仅返回已启用的模板）
    
    - **page**: 页码，从1开始
    - **page_size**: 每页数量，最大100
    - **category**: 可选，按分类筛选
    - **tag**: 可选，按标签筛选
    - **search**: 可选，搜索模板名称或描述
    """
    # 构建查询 - 预加载标签关系
    query = select(Template).options(selectinload(Template.tag_list)).where(Template.is_active == True)
    
    # 分类筛选
    if category:
        query = query.where(Template.category == category)
    
    # 标签筛选
    if tag:
        from backend.models.tag import Tag
        query = query.join(Template.tag_list).where(Tag.name == tag)
    
    # 搜索
    if search:
        search_pattern = f"%{search}%"
        query = query.where(
            (Template.name.ilike(search_pattern)) | 
            (Template.description.ilike(search_pattern))
        )
    
    # 排序
    query = query.order_by(Template.sort_order.asc(), Template.created_at.desc())
    
    # 计算总数
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar()
    
    # 分页
    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size)
    
    # 执行查询
    result = await db.execute(query)
    templates = result.scalars().all()
    
    return TemplateListResponse(
        total=total,
        items=[TemplateResponse.model_validate(t) for t in templates]
    )


@router.get("/categories", summary="获取所有分类")
async def get_categories(db: AsyncSession = Depends(get_db)):
    """获取所有可用的模板分类"""
    query = select(Template.category).where(
        Template.is_active == True,
        Template.category.isnot(None)
    ).distinct()
    
    result = await db.execute(query)
    categories = [row[0] for row in result.fetchall() if row[0]]
    
    return {"categories": categories}


@router.get("/{template_id}", response_model=TemplateResponse, summary="获取模板详情")
async def get_template(
    template_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    根据ID获取模板详情
    
    - **template_id**: 模板ID
    """
    query = select(Template).where(
        Template.id == template_id,
        Template.is_active == True
    )
    result = await db.execute(query)
    template = result.scalar_one_or_none()
    
    if not template:
        raise HTTPException(status_code=404, detail="模板不存在")
    
    return TemplateResponse.model_validate(template)
