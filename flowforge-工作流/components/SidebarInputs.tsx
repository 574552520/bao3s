import React, { useState, useEffect } from 'react';
import { GlobalInput } from '../types';
import { Plus, Trash2, Type, Hash, List, Image as ImageIcon, ToggleLeft, Save, Component, Layout, Box, Bookmark, GripHorizontal, Eye, EyeOff, Lock, Video, Upload, Grid } from 'lucide-react';

interface Props {
  inputs: GlobalInput[];
  previewVideoUrl?: string; 
  onPreviewVideoUpdate?: (url: string) => void; 
  onAdd: (template?: Partial<GlobalInput>) => void;
  onUpdate: (id: string, data: Partial<GlobalInput>) => void;
  onRemove: (id: string) => void;
  onReorder?: (newInputs: GlobalInput[]) => void;
}

const SidebarInputs: React.FC<Props> = ({ inputs, previewVideoUrl, onPreviewVideoUpdate, onAdd, onUpdate, onRemove, onReorder }) => {
  const [activeTab, setActiveTab] = useState<'library' | 'layers'>('layers');
  const [savedTemplates, setSavedTemplates] = useState<Partial<GlobalInput>[]>(() => {
    const saved = localStorage.getItem('flowforge_input_templates');
    return saved ? JSON.parse(saved) : [];
  });

  // 标准化视频 URL：移除多余斜杠，确保只有一个前导斜杠
  const normalizedVideoUrl = React.useMemo(() => {
    if (!previewVideoUrl) return '';
    
    let path = previewVideoUrl.trim();
    
    // 如果是完整 URL，直接返回
    if (path.startsWith('http://') || path.startsWith('https://')) {
      return path;
    }
    
    // 移除所有前导斜杠，然后添加一个
    path = path.replace(/^\/+/, '');
    const result = '/' + path;
    
    console.log('[SidebarInputs] URL标准化: ', previewVideoUrl, '->', result);
    return result;
  }, [previewVideoUrl]);

  // 调试日志
  useEffect(() => {
    console.log('[SidebarInputs] previewVideoUrl 原始值:', previewVideoUrl);
    console.log('[SidebarInputs] normalizedVideoUrl 标准化值:', normalizedVideoUrl);
    console.log('[SidebarInputs] previewVideoUrl 类型:', typeof previewVideoUrl);
    console.log('[SidebarInputs] previewVideoUrl 长度:', previewVideoUrl?.length);
  }, [previewVideoUrl]);

  const exposedInputs = inputs.filter(i => i.isExposed !== false);
  const hiddenInputs = inputs.filter(i => i.isExposed === false);

  useEffect(() => {
    localStorage.setItem('flowforge_input_templates', JSON.stringify(savedTemplates));
  }, [savedTemplates]);

  const handleSaveTemplate = (input: GlobalInput) => {
    const template: Partial<GlobalInput> = {
      label: input.label,
      type: input.type,
      options: input.options,
      defaultValue: input.defaultValue,
      variableName: input.variableName.replace(/_\d+$/, ''),
      isExposed: input.isExposed  // 保留当前的显示/隐藏状态
    };
    setSavedTemplates(prev => [...prev, template]);
    setActiveTab('library');
  };
  
  const removeTemplate = (index: number) => {
      setSavedTemplates(prev => prev.filter((_, i) => i !== index));
  };

  const handleVideoUpload = async (file: File | undefined) => {
      if (!file || !onPreviewVideoUpdate) return;
      if (file.size > 50 * 1024 * 1024) {
          alert('演示视频不能超过 50MB');
          return;
      }
      
      // 轻量化方案:直接上传到服务器,返回文件路径
      try {
          const formData = new FormData();
          formData.append('video', file);
          
          // 上传到后端临时存储
          const response = await fetch('/api/admin/upload-preview-video', {
              method: 'POST',
              body: formData
          });
          
          if (!response.ok) {
              throw new Error('上传失败');
          }
          
          const data = await response.json();
          // 返回的是服务器路径,例如 /storage/templates/preview_xxx.mp4
          onPreviewVideoUpdate(data.url);
      } catch (error) {
          console.error('视频上传失败:', error);
          alert('视频上传失败,请重试');
      }
  };

  const handleDragStart = (e: React.DragEvent, data: any) => {
    e.dataTransfer.setData('application/flowforge-dnd', JSON.stringify(data));
    e.dataTransfer.effectAllowed = 'move';
  };

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    e.dataTransfer.dropEffect = 'move';
  };

  const handleDrop = (e: React.DragEvent, targetInputId: string) => {
    e.preventDefault();
    e.stopPropagation();
    
    try {
      // 优先检查排序数据
      const reorderData = e.dataTransfer.getData('application/flowforge-reorder');
      
      if (reorderData) {
        const data = JSON.parse(reorderData);
        
        if (data.action === 'reorder' && data.inputId) {
          const sourceId = data.inputId;
          const targetId = targetInputId;
          
          if (sourceId === targetId) {
            return;
          }
          
          // 找到源和目标的索引
          const sourceIndex = inputs.findIndex(i => i.id === sourceId);
          const targetIndex = inputs.findIndex(i => i.id === targetId);
          
          if (sourceIndex === -1 || targetIndex === -1) {
            return;
          }
          
          // 创建新的数组并移动元素
          const newInputs = [...inputs];
          const [movedInput] = newInputs.splice(sourceIndex, 1);
          newInputs.splice(targetIndex, 0, movedInput);
          
          // 通知父组件更新顺序
          if (onReorder) {
            onReorder(newInputs);
          }
        }
      }
    } catch (err) {
      console.error('[拖拽排序] 错误:', err);
    }
  };

  const getIcon = (type: GlobalInput['type']) => {
    switch(type) {
      case 'text': return <Type className="w-3 h-3" />;
      case 'number': return <Hash className="w-3 h-3" />;
      case 'select': return <List className="w-3 h-3" />;
      case 'image': return <ImageIcon className="w-3 h-3" />;
      default: return <ToggleLeft className="w-3 h-3" />;
    }
  };

  // --- Presets Data ---
  const BASIC_TYPES = [
      { label: '文本', type: 'text', icon: <Type className="w-4 h-4" /> },
      { label: '图片', type: 'image', icon: <ImageIcon className="w-4 h-4" /> },
      { label: '下拉框', type: 'select', icon: <List className="w-4 h-4" /> },
      { label: '数字', type: 'number', icon: <Hash className="w-4 h-4" /> },
  ];

  const PRESETS = [
      { label: '提示词', type: 'text', variableName: 'prompt', defaultValue: 'A cinematic shot of...' },
      { label: '负向提示词', type: 'text', variableName: 'negative_prompt', defaultValue: 'nsfw, low quality' },
      { label: '画幅比例', type: 'select', variableName: 'aspect_ratio', options: ['1:1', '16:9', '9:16'], defaultValue: '16:9' },
      { label: '生成步数', type: 'number', variableName: 'steps', defaultValue: 30 },
      { label: '随机种子', type: 'number', variableName: 'seed', defaultValue: -1 },
  ];

  const renderInputCard = (input: GlobalInput, isHiddenSection: boolean) => {
    // 拖动开始处理函数
    const handleCardDragStart = (e: React.DragEvent) => {
      // 设置排序数据
      e.dataTransfer.setData('application/flowforge-reorder', JSON.stringify({ 
        action: 'reorder', 
        inputId: input.id 
      }));
      // 同时设置绑定数据供节点参数使用
      handleDragStart(e, { action: 'bind', variable: input.variableName, type: input.type });
      e.dataTransfer.effectAllowed = 'move';
    };

    return (
    <div 
        key={input.id}
        onDragOver={handleDragOver}
        onDrop={(e) => handleDrop(e, input.id)}
        className={`
            border rounded-lg p-3 relative group hover:shadow-lg transition-all animate-in slide-in-from-left-2 duration-300
            ${isHiddenSection 
                ? 'bg-gray-900/30 border-gray-800 border-dashed opacity-80 hover:opacity-100' 
                : 'bg-gray-800/50 border-gray-700 hover:border-gray-600'}
        `}
    >
        {/* 操作按钮区域 - 固定在右上角，不可拖动 */}
        <div className="absolute top-2 right-2 flex gap-1 opacity-0 group-hover:opacity-100 transition-opacity z-10">
            <button 
                onClick={() => onUpdate(input.id, { isExposed: !input.isExposed })}
                className={`p-1 rounded transition-colors ${!input.isExposed ? 'hover:bg-yellow-900/30 text-yellow-600' : 'hover:bg-purple-900/30 text-purple-400'}`}
                title={!input.isExposed ? "显示此字段" : "隐藏此字段"}
            >
                {!input.isExposed ? <EyeOff className="w-3 h-3" /> : <Eye className="w-3 h-3" />}
            </button>
            <button 
                onClick={() => handleSaveTemplate(input)}
                className="p-1 rounded hover:bg-blue-900/30 text-blue-400 transition-colors"
                title="保存为模板"
            >
                <Save className="w-3 h-3" />
            </button>
            <button 
                onClick={() => onRemove(input.id)}
                className="p-1 rounded hover:bg-red-900/30 text-red-400 transition-colors"
                title="删除字段"
            >
                <Trash2 className="w-3 h-3" />
            </button>
        </div>

        {/* 拖动手柄区域 - 只有这里可以拖动 */}
        <div 
            draggable={true}
            onDragStart={handleCardDragStart}
            className="flex items-center gap-2 mb-2 pr-20 pl-1 rounded-lg py-1 -mx-1 px-2 cursor-grab active:cursor-grabbing hover:bg-white/5"
        >
            <GripHorizontal className="w-4 h-4 text-gray-600 flex-shrink-0" />
            <span className={`p-1.5 rounded ${isHiddenSection ? 'bg-gray-800 text-gray-500' : 'bg-gray-800 text-gray-400'}`}>
                {getIcon(input.type)}
            </span>
            <div className="flex flex-col min-w-0 flex-1">
                <span className={`text-xs font-mono px-1.5 py-0.5 rounded truncate max-w-[120px] 
                    ${isHiddenSection ? 'text-yellow-600 bg-yellow-900/10' : 'text-purple-400 bg-purple-400/10'}`} 
                >
                    {`{{user.${input.variableName}}}`}
                </span>
            </div>
        </div>
        
        {/* 输入字段区域 - 阻止拖动 */}
        <div 
            className="space-y-2 pl-4"
            onDragStart={(e) => e.stopPropagation()}
            draggable={false}
        >
            <input 
                type="text" 
                value={input.label}
                onChange={(e) => onUpdate(input.id, { label: e.target.value })}
                className={`w-full bg-transparent border-b text-sm py-1 outline-none font-medium
                    ${isHiddenSection ? 'border-gray-800 text-gray-500 focus:border-yellow-600' : 'border-gray-700 text-white focus:border-purple-500'}
                `}
                placeholder="字段标签 (Label)"
                draggable={false}
            />
            {input.type === 'text' && (
                <textarea 
                    value={input.defaultValue || ''}
                    onChange={(e) => onUpdate(input.id, { defaultValue: e.target.value })}
                    className="w-full bg-gray-900/50 border border-gray-700 rounded px-2 py-1 text-xs text-gray-300 min-h-[32px] focus:outline-none focus:border-purple-500/50 mt-1"
                    placeholder="默认值..."
                    draggable={false}
                />
            )}
        </div>
    </div>
  )};  // 关闭 renderInputCard 函数

  return (
    <div className="flex flex-col h-full">
        <div className="p-4 border-b border-gray-800">
            <div className="flex bg-gray-950/50 p-1 rounded-lg border border-gray-800">
                <button 
                    onClick={() => setActiveTab('layers')}
                    className={`flex-1 flex items-center justify-center gap-2 py-1.5 rounded text-xs font-medium transition-all ${activeTab === 'layers' ? 'bg-gray-800 text-white shadow-sm' : 'text-gray-500 hover:text-gray-300'}`}
                >
                    <List className="w-3.5 h-3.5" /> 已添加组件
                </button>
                <button 
                    onClick={() => setActiveTab('library')}
                    className={`flex-1 flex items-center justify-center gap-2 py-1.5 rounded text-xs font-medium transition-all ${activeTab === 'library' ? 'bg-gray-800 text-white shadow-sm' : 'text-gray-500 hover:text-gray-300'}`}
                >
                    <Component className="w-3.5 h-3.5" /> 组件库
                </button>
            </div>
        </div>

        <div className="flex-1 overflow-y-auto p-4 custom-scrollbar">
            {activeTab === 'layers' && (
                <div className="space-y-6">
                    <div className="p-3 bg-gray-900/40 border border-gray-800 rounded-lg group hover:border-gray-700 transition-colors">
                        <div className="flex items-center justify-between mb-2">
                            <span className="text-[10px] font-bold text-gray-400 uppercase tracking-wider flex items-center gap-1.5">
                                <Video className="w-3 h-3 text-orange-400" />
                                演示视频
                            </span>
                            {previewVideoUrl && onPreviewVideoUpdate && (
                                <button onClick={() => onPreviewVideoUpdate('')} className="text-gray-500 hover:text-red-400"><Trash2 className="w-3 h-3" /></button>
                            )}
                        </div>
                        {normalizedVideoUrl ? (
                            <div className="relative rounded-md overflow-hidden border border-gray-700 bg-black aspect-video">
                                <video 
                                    src={normalizedVideoUrl}
                                    className="w-full h-full object-contain" 
                                    controls 
                                    onError={(e) => {
                                        console.error('[Video Error] 视频加载失败');
                                        console.error('  原始传入URL:', previewVideoUrl);
                                        console.error('  标准化URL:', normalizedVideoUrl);
                                        console.error('  实际src:', e.currentTarget.src);
                                    }}
                                    onLoadStart={() => {
                                        console.log('[Video] 开始加载:', normalizedVideoUrl);
                                    }}
                                    onLoadedData={() => {
                                        console.log('[Video] ✓ 加载成功');
                                    }}
                                />
                            </div>
                        ) : (
                            <label className="flex flex-col items-center justify-center border border-dashed border-gray-700 bg-gray-900/30 rounded-md py-4 hover:border-orange-500/50 cursor-pointer transition-all gap-2">
                                <Upload className="w-4 h-4 text-gray-400" />
                                <span className="text-xs text-gray-500">上传效果视频</span>
                                <input type="file" accept="video/*" className="hidden" onChange={(e) => handleVideoUpload(e.target.files?.[0])} />
                            </label>
                        )}
                    </div>

                    <div className="h-px bg-gray-800/50 my-1"></div>

                    {exposedInputs.length > 0 && (
                        <div>
                             <div className="flex items-center gap-2 mb-2 px-1">
                                <Eye className="w-3 h-3 text-purple-400" />
                                <span className="text-[10px] font-bold text-gray-500 uppercase tracking-wider">用户输入</span>
                             </div>
                             <div className="space-y-3">
                                 {exposedInputs.map(input => renderInputCard(input, false))}
                             </div>
                        </div>
                    )}

                    {hiddenInputs.length > 0 && (
                        <div>
                             <div className="flex items-center gap-2 mb-2 px-1 mt-4 border-t border-gray-800 pt-4">
                                <EyeOff className="w-3 h-3 text-yellow-600" />
                                <span className="text-[10px] font-bold text-gray-500 uppercase tracking-wider">内部变量</span>
                             </div>
                             <div className="space-y-3">
                                 {hiddenInputs.map(input => renderInputCard(input, true))}
                             </div>
                        </div>
                    )}
                </div>
            )}

            {activeTab === 'library' && (
                <div className="space-y-6">
                    <div>
                        <p className="text-[10px] font-bold text-gray-500 uppercase tracking-wider mb-2">基础组件 (Drag & Drop)</p>
                        <div className="grid grid-cols-2 gap-2">
                            {BASIC_TYPES.map((t) => (
                                <button 
                                    key={t.type} 
                                    draggable
                                    onDragStart={(e) => handleDragStart(e, { action: 'create', template: { type: t.type, label: t.label } })}
                                    onClick={() => onAdd({ type: t.type as GlobalInput['type'] })}
                                    className="flex flex-col items-center justify-center gap-1.5 bg-gray-800 hover:bg-gray-700 hover:text-purple-300 hover:border-purple-500/50 p-3 rounded-lg border border-gray-700 transition-all group cursor-grab active:cursor-grabbing hover:shadow-lg hover:-translate-y-0.5"
                                >
                                    <div className="text-gray-400 group-hover:text-purple-300 transition-colors">{t.icon}</div>
                                    <span className="text-xs">{t.label}</span>
                                </button>
                            ))}
                        </div>
                    </div>

                    <div>
                        <p className="text-[10px] font-bold text-gray-500 uppercase tracking-wider mb-2">常用预设</p>
                        <div className="space-y-2">
                            {PRESETS.map((p, i) => (
                                <button 
                                    key={i}
                                    draggable
                                    onDragStart={(e) => handleDragStart(e, { action: 'create', template: p })}
                                    onClick={() => onAdd(p as Partial<GlobalInput>)}
                                    className="w-full flex items-center gap-3 p-2 rounded-lg border border-gray-800 bg-gray-900/50 hover:bg-gray-800 hover:border-gray-600 transition-all text-left group cursor-grab active:cursor-grabbing"
                                >
                                    <div className="p-2 bg-gray-800 rounded group-hover:bg-gray-700 text-gray-400">
                                        {getIcon(p.type as any)}
                                    </div>
                                    <div className="flex-1 min-w-0">
                                        <div className="text-xs font-medium text-gray-300 group-hover:text-white">{p.label}</div>
                                        <div className="text-[10px] text-gray-500 font-mono truncate">{`{{user.${p.variableName}}}`}</div>
                                    </div>
                                    <Plus className="w-4 h-4 text-gray-600 group-hover:text-white" />
                                </button>
                            ))}
                        </div>
                    </div>

                     <div>
                        <div className="flex items-center justify-between mb-2">
                            <p className="text-[10px] font-bold text-gray-500 uppercase tracking-wider">我的模板</p>
                            {savedTemplates.length > 0 && <span className="text-[10px] bg-gray-800 px-1.5 rounded text-gray-400">{savedTemplates.length}</span>}
                        </div>
                        {savedTemplates.length === 0 ? (
                            <div className="p-4 border border-dashed border-gray-800 rounded-lg text-center">
                                <p className="text-xs text-gray-500">暂无保存的模板</p>
                            </div>
                        ) : (
                            <div className="space-y-2">
                                {savedTemplates.map((p, i) => (
                                    <div key={i} className="group relative flex items-center gap-3 p-2 rounded-lg border border-purple-900/30 bg-purple-900/10 hover:bg-purple-900/20 hover:border-purple-500/30 transition-all text-left">
                                        <button 
                                            className="flex-1 flex items-center gap-3 min-w-0 cursor-grab active:cursor-grabbing"
                                            draggable
                                            onDragStart={(e) => handleDragStart(e, { action: 'create', template: p })}
                                            onClick={() => onAdd(p)}
                                        >
                                            <div className="p-2 bg-purple-900/30 rounded text-purple-300">
                                                {getIcon(p.type as any)}
                                            </div>
                                            <div className="min-w-0">
                                                <div className="text-xs font-medium text-purple-200">{p.label}</div>
                                            </div>
                                        </button>
                                        <button onClick={() => removeTemplate(i)} className="opacity-0 group-hover:opacity-100 p-1.5 hover:bg-red-900/50 hover:text-red-300 text-gray-500 rounded transition-all absolute right-2">
                                            <Trash2 className="w-3.5 h-3.5" />
                                        </button>
                                    </div>
                                ))}
                            </div>
                        )}
                    </div>
                </div>
            )}
        </div>
    </div>
  );
};

export default SidebarInputs;