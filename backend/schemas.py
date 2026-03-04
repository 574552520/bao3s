"""
Pydantic Schemas - 数据验证和序列化
"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, model_validator
from enum import Enum


# ============== 枚举 ==============

class TemplateType(str, Enum):
    """模板类型"""
    FIRST_FRAME = "first_frame"
    FIRST_LAST_FRAME = "first_last_frame"


class FixedFramePosition(str, Enum):
    """固定帧位置"""
    FIRST = "first"
    LAST = "last"


class TaskStatus(str, Enum):
    """任务状态"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


# ============== 工作流 Schemas ==============

class GlobalInput(BaseModel):
    """FlowForge 全局输入定义"""
    id: str
    label: str
    type: str  # 'text' | 'number' | 'select' | 'image' | 'boolean'
    options: Optional[List[str]] = None
    defaultValue: Optional[Any] = None
    description: Optional[str] = None
    variableName: str
    isExposed: Optional[bool] = True


class WorkflowNode(BaseModel):
    """FlowForge 工作流节点"""
    id: str
    type: str  # 'llm' | 'image-gen' | 'video-gen' | 'utility'
    title: str
    modelId: str
    parameters: Dict[str, Any] = Field(default_factory=dict)


class FlowForgeWorkflow(BaseModel):
    """FlowForge 完整工作流配置"""
    id: str
    name: str
    description: str
    previewVideoUrl: Optional[str] = None
    inputs: List[GlobalInput] = Field(default_factory=list)
    nodes: List[WorkflowNode] = Field(default_factory=list)


# ============== 模板 Schemas ==============

class TemplateBase(BaseModel):
    """模板基础字段"""
    name: str = Field(..., min_length=1, max_length=100, description="模板名称")
    description: Optional[str] = Field(None, description="模板描述")
    template_type: TemplateType = Field(default=TemplateType.FIRST_FRAME, description="模板类型")
    fixed_frame_url: Optional[str] = Field(None, description="固定帧图片路径(已弃用)")
    fixed_frame_position: Optional[FixedFramePosition] = Field(None, description="固定帧位置")
    
    # 首帧配置
    first_frame_reference_url: Optional[str] = Field(None, description="首帧参考图路径")
    first_frame_system_prompt: Optional[str] = Field(None, description="首帧系统提示词（用于指导LLM生成图像提示词）")
    first_frame_fixed_url: Optional[str] = Field(None, description="首帧固定图片路径")
    
    # 尾帧配置
    last_frame_reference_url: Optional[str] = Field(None, description="尾帧参考图路径")
    last_frame_system_prompt: Optional[str] = Field(None, description="尾帧系统提示词（用于指导LLM生成图像提示词）")
    last_frame_fixed_url: Optional[str] = Field(None, description="尾帧固定图片路径")
    last_frame_image_prompt: Optional[str] = Field(None, description="尾帧图像生成提示词（默认）")
    
    image_prompt: str = Field(..., description="图像生成提示词模板（默认/备用）")
    video_prompt: str = Field(..., description="视频生成提示词模板")
    category: Optional[str] = Field(None, max_length=50, description="分类")
    tags: Optional[str] = Field(None, max_length=200, description="标签，逗号分隔")
    is_active: bool = Field(default=True, description="是否启用")
    sort_order: int = Field(default=0, description="排序顺序")
    
    # FlowForge 工作流配置
    workflow_config: Optional[Dict[str, Any]] = Field(None, description="FlowForge 工作流配置")


class TemplateCreate(TemplateBase):
    """创建模板请求"""
    pass


class TemplateUpdate(BaseModel):
    """更新模板请求 - 所有字段可选"""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = None
    thumbnail: Optional[str] = None
    preview_video: Optional[str] = None
    template_type: Optional[TemplateType] = None
    fixed_frame_url: Optional[str] = None
    fixed_frame_position: Optional[FixedFramePosition] = None
    
    # 首帧配置
    first_frame_reference_url: Optional[str] = None
    first_frame_system_prompt: Optional[str] = None
    first_frame_fixed_url: Optional[str] = None
    
    # 尾帧配置
    last_frame_reference_url: Optional[str] = None
    last_frame_system_prompt: Optional[str] = None
    last_frame_fixed_url: Optional[str] = None
    last_frame_image_prompt: Optional[str] = None
    
    image_prompt: Optional[str] = None
    video_prompt: Optional[str] = None
    category: Optional[str] = None
    tags: Optional[str] = None
    tag_ids: Optional[List[str]] = None  # 标签ID列表
    is_active: Optional[bool] = None
    sort_order: Optional[int] = None
    
    # FlowForge 工作流配置
    workflow_config: Optional[Dict[str, Any]] = None


class TagInfo(BaseModel):
    """标签信息"""
    id: str
    name: str
    color: Optional[str] = None


class TemplateResponse(TemplateBase):
    """模板响应"""
    id: str
    thumbnail: Optional[str] = None
    preview_video: Optional[str] = None
    use_count: int = 0
    tag_list: List[TagInfo] = Field(default_factory=list, description="标签列表")
    created_at: datetime
    updated_at: datetime
    workflow_config: Optional[Dict[str, Any]] = None
    
    # 继承自 TemplateBase 的字段会自动包含首帧/尾帧配置
    
    @model_validator(mode='before')
    @classmethod
    def convert_tag_list(cls, data):
        """转换 tag_list 从 SQLAlchemy 对象到字典"""
        if isinstance(data, dict):
            return data
        
        # 如果是 SQLAlchemy 模型对象
        if hasattr(data, '__dict__'):
            result = {}
            for key in ['id', 'name', 'description', 'thumbnail', 'preview_video', 
                       'template_type', 'category', 'use_count', 'created_at', 
                       'updated_at', 'workflow_config', 'image_prompt', 'video_prompt',
                       'is_active', 'sort_order', 'tags']:
                if hasattr(data, key):
                    result[key] = getattr(data, key)
            
            # 特殊处理 tag_list
            if hasattr(data, 'tag_list'):
                tag_list = getattr(data, 'tag_list')
                if tag_list:
                    result['tag_list'] = [
                        {
                            'id': tag.id,
                            'name': tag.name,
                            'color': tag.color if hasattr(tag, 'color') else None
                        }
                        for tag in tag_list
                    ]
                else:
                    result['tag_list'] = []
            else:
                result['tag_list'] = []
            
            return result
        
        return data
    
    class Config:
        from_attributes = True


class TemplateListResponse(BaseModel):
    """模板列表响应"""
    total: int
    items: List[TemplateResponse]


# ============== 任务 Schemas ==============

class TaskCreate(BaseModel):
    """创建任务请求"""
    template_id: str = Field(..., description="模板ID")


class TaskResponse(BaseModel):
    """任务响应"""
    id: str
    template_id: str
    status: TaskStatus
    progress: int = Field(ge=0, le=100)
    current_step: Optional[str] = None
    input_image: str
    generated_image: Optional[str] = None
    output_video: Optional[str] = None
    error_message: Optional[str] = None
    execution_log: Optional[str] = None  # JSON 格式的执行步骤日志
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class TaskListResponse(BaseModel):
    """任务列表响应"""
    total: int
    items: List[TaskResponse]


class TaskProgress(BaseModel):
    """任务进度推送"""
    task_id: str
    status: TaskStatus
    progress: int
    current_step: Optional[str] = None
    output_video: Optional[str] = None
    error_message: Optional[str] = None


# ============== 通用响应 ==============

class MessageResponse(BaseModel):
    """通用消息响应"""
    message: str
    success: bool = True


class ErrorResponse(BaseModel):
    """错误响应"""
    detail: str
    error_code: Optional[str] = None
