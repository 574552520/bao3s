import React, { useState, useMemo, useRef, useEffect, useCallback } from 'react';
import { 
  Layout, 
  Settings, 
  Play, 
  Plus, 
  Trash2, 
  ArrowRight, 
  Box, 
  Type, 
  Image as ImageIcon, 
  Video, 
  Wand2, 
  Menu,
  X,
  ChevronRight,
  Database,
  Layers,
  ChevronDown,
  Save,
  FolderOpen,
  FilePlus,
  Copy,
  Pencil,
  CheckCircle2,
  AlertCircle
} from 'lucide-react';
import { GlobalInput, Workflow, WorkflowNode, NodeType, ModelDefinition } from './types';
import { AVAILABLE_MODELS, MOCK_INITIAL_WORKFLOW } from './constants';

// Components
import SidebarInputs from './components/SidebarInputs';
import PipelineCanvas from './components/PipelineCanvas';
import ConfigPanel from './components/ConfigPanel';
import PreviewModal from './components/PreviewModal';

// --- Simple Toast Component ---
interface ToastMsg {
  id: number;
  text: string;
  type: 'success' | 'error' | 'info';
}

const App: React.FC = () => {
  // 检测是否在 iframe 中
  const isInIframe = window.self !== window.top;
  
  // 创建空白工作流
  const createBlankWorkflow = (): Workflow => ({
    id: `wf-${Date.now()}`,
    name: '',  // 空名称，强制用户输入
    description: '',
    inputs: [],
    nodes: [],
    previewVideoUrl: ''
  });
  
  // State
  const [savedWorkflows, setSavedWorkflows] = useState<Workflow[]>(() => {
    // 如果在 iframe 中，不使用 localStorage（避免存储超限）
    if (isInIframe) {
      return [];
    }
    // 独立模式才使用 localStorage
    const saved = localStorage.getItem('flowforge_workflows');
    return saved ? JSON.parse(saved) : [MOCK_INITIAL_WORKFLOW];
  });

  const [workflow, setWorkflow] = useState<Workflow>(() => {
    // iframe 模式：空白工作流
    if (isInIframe) {
      return createBlankWorkflow();
    }
    // 独立模式：第一个已保存的工作流
    return savedWorkflows[0] || createBlankWorkflow();
  });
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null);
  const [showPreview, setShowPreview] = useState(false);
  
  // Toast State
  const [toasts, setToasts] = useState<ToastMsg[]>([]);

  // Toolbar Dropdown State
  const [activeMenu, setActiveMenu] = useState<string | null>(null);
  const toolbarRef = useRef<HTMLDivElement>(null); 
  const menuRef = useRef<HTMLDivElement>(null);    

  const showToast = useCallback((text: string, type: ToastMsg['type'] = 'success') => {
      const id = Date.now();
      setToasts(prev => [...prev, { id, text, type }]);
      setTimeout(() => {
          setToasts(prev => prev.filter(t => t.id !== id));
      }, 3000);
  }, []);
  
  // 与父窗口通信
  useEffect(() => {
    if (!isInIframe) return;
    
    const handleMessage = (event: MessageEvent) => {
      const { type, payload } = event.data;
      
      console.log('[FlowForge] ===== 收到消息 =====');
      console.log('[FlowForge] 消息类型:', type);
      
      if (type === 'LOAD_WORKFLOW' && payload) {
        console.log('[FlowForge] ===== 开始加载工作流 =====');
        console.log('[FlowForge] payload:', payload);
        console.log('[FlowForge] payload.id:', payload.id);
        console.log('[FlowForge] payload.name:', payload.name);
        console.log('[FlowForge] payload.previewVideoUrl:', payload.previewVideoUrl);
        console.log('[FlowForge] payload.previewVideoUrl 类型:', typeof payload.previewVideoUrl);
        console.log('[FlowForge] payload.previewVideoUrl 长度:', payload.previewVideoUrl?.length);
        
        setWorkflow(payload);
        console.log('[FlowForge] ✓ setWorkflow 已调用');
        
        // 延迟显示提示,确保状态已更新
        setTimeout(() => {
          showToast('工作流已加载', 'success');
          console.log('[FlowForge] ===== 加载完成 =====');
          console.log('[FlowForge] payload.previewVideoUrl (再次确认):', payload.previewVideoUrl);
        }, 100);
      }
      
      if (type === 'GET_WORKFLOW') {
        console.log('[FlowForge] 收到 GET_WORKFLOW 请求');
        console.log('[FlowForge] 发送当前工作流:', workflow);
        window.parent.postMessage({
          type: 'WORKFLOW_DATA',
          payload: workflow
        }, '*');
      }
    };
    
    window.addEventListener('message', handleMessage);
    return () => window.removeEventListener('message', handleMessage);
  }, [workflow, isInIframe, showToast]);

  // 监控 workflow.previewVideoUrl 的变化
  useEffect(() => {
    console.log('[FlowForge] workflow.previewVideoUrl 已更新:', workflow.previewVideoUrl);
    console.log('[FlowForge] workflow.previewVideoUrl 类型:', typeof workflow.previewVideoUrl);
  }, [workflow.previewVideoUrl]);

  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      const target = event.target as Node;
      const insideToolbar = toolbarRef.current && toolbarRef.current.contains(target);
      const insideMenu = menuRef.current && menuRef.current.contains(target);

      if (!insideToolbar && !insideMenu) {
        setActiveMenu(null);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  useEffect(() => {
    // 只在独立模式下保存到 localStorage，避免 iframe 中存储超限
    if (!isInIframe && savedWorkflows.length > 0) {
      try {
        // 移除 previewVideoUrl（base64 太大）再保存
        const workflowsToSave = savedWorkflows.map(wf => ({
          ...wf,
          previewVideoUrl: wf.previewVideoUrl ? '(removed)' : undefined
        }));
        localStorage.setItem('flowforge_workflows', JSON.stringify(workflowsToSave));
      } catch (e) {
        console.warn('Failed to save workflows to localStorage:', e);
      }
    }
  }, [savedWorkflows, isInIframe]);

  const isDirty = useMemo(() => {
    const saved = savedWorkflows.find(w => w.id === workflow.id);
    if (!saved) return true; 
    return JSON.stringify(saved) !== JSON.stringify(workflow);
  }, [workflow, savedWorkflows]);

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key === 's') {
        e.preventDefault();
        handleSave();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [workflow]);

  // --- Actions ---

  const handleNewWorkflow = (e?: React.MouseEvent) => {
    if (e) {
        e.preventDefault();
        e.stopPropagation();
    }
    
    if (isDirty) {
        if (!confirm('当前工作流有未保存的修改，建议先保存。确定要新建吗？')) return;
    }

    const newWorkflow: Workflow = {
      id: `wf-${Date.now()}`,
      name: '未命名工作流',
      description: '一个新的空白工作流',
      inputs: [],
      nodes: [],
      previewVideoUrl: ''
    };
    
    setSavedWorkflows(prev => [...prev, newWorkflow]);
    setWorkflow(newWorkflow);
    setSelectedNodeId(null);
    setActiveMenu(null);
    showToast('已新建空白工作流');
  };

  const handleDeleteWorkflow = (e: React.MouseEvent, id: string) => {
      e.stopPropagation();
      if (!confirm('确定要删除这个工作流存档吗？无法撤销。')) return;
      
      const newSaved = savedWorkflows.filter(w => w.id !== id);
      setSavedWorkflows(newSaved);
      
      // If we deleted the current one, switch to the first available or create new
      if (id === workflow.id) {
          if (newSaved.length > 0) {
              setWorkflow(newSaved[0]);
          } else {
              handleNewWorkflow(); 
          }
      }
      showToast('工作流已删除', 'info');
  };

  const handleSave = () => {
    // 验证名称
    if (!workflow.name || workflow.name.trim() === '') {
      showToast('请输入工作流名称', 'error');
      return;
    }
    
    // 在 iframe 模式下，直接保存到后端
    if (isInIframe) {
      window.parent.postMessage({
        type: 'WORKFLOW_SAVED',
        payload: workflow
      }, '*');
      showToast('工作流已保存');
      return;
    }
    
    // 独立模式：保存或更新当前工作流
    setSavedWorkflows(prev => {
      const existingIndex = prev.findIndex(w => w.id === workflow.id);
      
      if (existingIndex !== -1) {
        // 已存在：更新
        const updated = [...prev];
        updated[existingIndex] = workflow;
        showToast('工作流已更新');
        return updated;
      } else {
        // 新工作流：添加到列表
        showToast('工作流已保存');
        return [...prev, workflow];
      }
    });
  };

  const handleSaveAs = () => {
    const name = prompt('请输入新工作流名称:', `${workflow.name} (副本)`);
    if (!name || !name.trim()) return;

    // 在 iframe 模式下，发送另存为消息给父窗口
    if (isInIframe) {
      window.parent.postMessage({
        type: 'WORKFLOW_SAVE_AS',
        payload: {
          ...workflow,
          name: name.trim()
        }
      }, '*');
      showToast('正在创建新工作流副本...');
      return;
    }
    
    // 独立模式：创建副本
    const newWorkflow: Workflow = {
      ...workflow,
      id: `wf-${Date.now()}`,
      name: name,
    };

    setSavedWorkflows(prev => [...prev, newWorkflow]);
    setWorkflow(newWorkflow);
    showToast('副本已创建并切换');
  };

  const handleLoadWorkflow = (w: Workflow) => {
    if (isDirty) {
        if (!confirm('当前工作流有未保存的修改，确定要切换吗？')) return;
    }
    setWorkflow(w);
    setSelectedNodeId(null);
    setActiveMenu(null);
    showToast(`已切换到: ${w.name}`);
  };

  const addInput = (input: GlobalInput) => {
    setWorkflow(prev => ({ ...prev, inputs: [...prev.inputs, input] }));
  };

  const handleManualAddInput = (template?: Partial<GlobalInput>) => {
    const type = template?.type || 'text';
    const baseVar = template?.variableName || (type === 'image' ? 'image' : 'input');
    const uniqueSuffix = Date.now().toString().slice(-4);
    
    const newInput: GlobalInput = {
      id: `inp-${Date.now()}`,
      label: template?.label || `新 ${type} 输入`,
      type,
      variableName: `${baseVar}_${uniqueSuffix}`,
      options: template?.options || (type === 'select' ? ['选项 A', '选项 B'] : undefined),
      defaultValue: template?.defaultValue,
      isExposed: template?.isExposed !== undefined ? template.isExposed : true  // 保留模板的显示/隐藏状态
    };
    addInput(newInput);
  };

  const updateInput = (id: string, updates: Partial<GlobalInput>) => {
    setWorkflow(prev => ({
      ...prev,
      inputs: prev.inputs.map(i => i.id === id ? { ...i, ...updates } : i)
    }));
  };

  const removeInput = (id: string) => {
    const inputToRemove = workflow.inputs.find(i => i.id === id);
    if (!inputToRemove) return;

    const varToken = `{{user.${inputToRemove.variableName}}}`;

    const cleanedNodes = workflow.nodes.map(node => {
      const newParams = { ...node.parameters };
      let hasChanges = false;

      Object.keys(newParams).forEach(key => {
        const val = newParams[key];
        if (typeof val === 'string' && val.includes(varToken)) {
          hasChanges = true;
          if (val === varToken) {
            newParams[key] = ''; 
          } else {
            newParams[key] = val.replace(varToken, '').trim(); 
          }
        }
      });

      return hasChanges ? { ...node, parameters: newParams } : node;
    });

    setWorkflow(prev => ({
      ...prev,  // 保留所有现有属性
      inputs: prev.inputs.filter(i => i.id !== id),
      nodes: cleanedNodes
    }));
  };

  const reorderInputs = (newInputs: GlobalInput[]) => {
    setWorkflow(prev => ({ ...prev, inputs: newInputs }));
  };

  const handlePreviewVideoUpdate = (url: string) => {
      setWorkflow(prev => ({ ...prev, previewVideoUrl: url }));
  };

  const addNode = (modelId: string) => {
    const modelDef = AVAILABLE_MODELS.find(m => m.id === modelId);
    if (!modelDef) return;

    const newNode: WorkflowNode = {
      id: `node-${Date.now()}`,
      type: modelDef.type,
      title: modelDef.name,
      modelId: modelDef.id,
      parameters: {} 
    };

    modelDef.params.forEach(p => {
        if (p.default !== undefined) {
            newNode.parameters[p.key] = p.default;
        }
    });

    setWorkflow(prev => ({ ...prev, nodes: [...prev.nodes, newNode] }));
    setSelectedNodeId(newNode.id);
    setActiveMenu(null);
  };

  const updateNode = (id: string, updates: Partial<WorkflowNode>) => {
    setWorkflow(prev => ({
      ...prev,
      nodes: prev.nodes.map(n => n.id === id ? { ...n, ...updates } : n)
    }));
  };

  const removeNode = (id: string) => {
    setWorkflow(prev => {
      const newNodes = prev.nodes.filter(n => n.id !== id);
      
      // 检查哪些用户输入仍被使用
      const usedInputIds = new Set<string>();
      
      // 遍历剩余节点，收集所有被引用的用户输入
      newNodes.forEach(node => {
        const paramsStr = JSON.stringify(node.parameters);
        // 查找所有 {{user.xxx}} 引用
        const userMatches = paramsStr.matchAll(/\{\{user\.([^}]+)\}\}/g);
        for (const match of userMatches) {
          const varName = match[1];
          // 找到对应的输入ID
          const input = prev.inputs?.find(inp => inp.variableName === varName);
          if (input) {
            usedInputIds.add(input.id);
          }
        }
      });
      
      // 过滤掉未使用的用户输入
      const newInputs = prev.inputs?.filter(inp => usedInputIds.has(inp.id)) || [];
      
      console.log('[App] 删除节点后清理用户输入:');
      console.log('[App] - 删除的节点:', id);
      console.log('[App] - 剩余节点数:', newNodes.length);
      console.log('[App] - 使用中的输入:', Array.from(usedInputIds));
      console.log('[App] - 清理前输入数:', prev.inputs?.length || 0);
      console.log('[App] - 清理后输入数:', newInputs.length);
      
      return {
        ...prev,
        nodes: newNodes,
        inputs: newInputs
      };
    });
    
    if (selectedNodeId === id) setSelectedNodeId(null);
  };

  // Helper for quick start
  const quickStartAdd = (type: NodeType) => {
      const model = AVAILABLE_MODELS.find(m => m.type === type);
      if (model) addNode(model.id);
  }

  const selectedNode = workflow.nodes.find(n => n.id === selectedNodeId);
  const getModelsByType = (type: NodeType) => AVAILABLE_MODELS.filter(m => m.type === type);

  const renderAddButton = (label: string, type: NodeType, icon: React.ReactNode, colorClass: string) => {
      const models = getModelsByType(type);
      const isActive = activeMenu === type;

      return (
          <div className="relative">
              <button 
                  onClick={() => setActiveMenu(isActive ? null : type)}
                  className={`px-3 py-1.5 text-xs font-medium rounded flex items-center gap-1.5 transition-all
                      ${isActive ? 'bg-gray-700 text-white' : 'hover:bg-gray-700 text-gray-300'}
                  `}
              >
                  {icon} {label} <ChevronDown className={`w-3 h-3 transition-transform ${isActive ? 'rotate-180' : ''}`} />
              </button>

              {isActive && (
                  <div className="absolute top-full right-0 mt-2 w-56 bg-gray-800 border border-gray-700 rounded-lg shadow-xl z-50 overflow-hidden animate-in fade-in zoom-in-95 duration-100">
                      <div className="px-3 py-2 text-[10px] font-semibold text-gray-500 border-b border-gray-700 bg-gray-850">
                          选择 {label} 模型
                      </div>
                      <div className="p-1">
                          {models.map(model => (
                              <button
                                  key={model.id}
                                  onClick={() => addNode(model.id)}
                                  className="w-full text-left px-3 py-2 text-xs rounded hover:bg-purple-900/30 hover:text-purple-300 text-gray-300 flex items-center justify-between group"
                              >
                                  <span>{model.name}</span>
                                  <Plus className="w-3 h-3 opacity-0 group-hover:opacity-100" />
                              </button>
                          ))}
                      </div>
                  </div>
              )}
          </div>
      );
  };

  return (
    <div className="flex h-screen bg-gray-950 text-gray-200 font-sans selection:bg-purple-500/30 relative">
      
      {/* Toast Container */}
      <div className="fixed top-4 left-1/2 -translate-x-1/2 z-[100] flex flex-col gap-2 pointer-events-none">
          {toasts.map(t => (
              <div key={t.id} className={`
                  pointer-events-auto px-4 py-2 rounded-full shadow-2xl flex items-center gap-2 text-sm font-medium animate-in fade-in slide-in-from-top-4
                  ${t.type === 'error' ? 'bg-red-900/90 text-red-100' : 'bg-gray-800/90 text-white border border-gray-700'}
              `}>
                  {t.type === 'success' && <CheckCircle2 className="w-4 h-4 text-green-400" />}
                  {t.type === 'error' && <AlertCircle className="w-4 h-4 text-red-400" />}
                  {t.text}
              </div>
          ))}
      </div>

      {/* 1. Left Panel: User Inputs */}
      <div className="w-80 border-r border-gray-800 flex flex-col bg-gray-900/50">
        <div className="flex-1 overflow-hidden flex flex-col min-h-0">
          <SidebarInputs 
            inputs={workflow.inputs}
            previewVideoUrl={workflow.previewVideoUrl}
            onPreviewVideoUpdate={handlePreviewVideoUpdate}
            onAdd={handleManualAddInput} 
            onUpdate={updateInput}
            onRemove={removeInput}
            onReorder={reorderInputs}
          />
        </div>

        <div className="flex-shrink-0 p-4 border-t border-gray-800 bg-gray-900/80">
           <button 
             onClick={() => setShowPreview(true)}
             className="w-full py-2 bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-500 hover:to-indigo-500 text-white rounded-md font-medium flex items-center justify-center gap-2 shadow-lg shadow-purple-900/20 transition-all"
           >
             <Play className="w-4 h-4 fill-current" />
             预览用户应用
           </button>
        </div>
      </div>

      {/* 2. Middle Panel: Workflow Canvas */}
      <div className="flex-1 flex flex-col min-w-0 bg-[url('https://grainy-gradients.vercel.app/noise.svg')] bg-gray-950">
        {/* Header - 改为双行布局 */}
        <div className="border-b border-gray-800 bg-gray-900/80 backdrop-blur-md z-20">
          {/* 第一行：工作流信息和保存按钮 */}
          <div className="h-16 flex items-center justify-between px-6">
            <div className="flex items-center gap-4 flex-1 min-w-0">
               {/* Title & Description Editor */}
               <div className="flex flex-col gap-0.5 flex-1 min-w-0">
                  {/* Title */}
                  <div className="flex items-center gap-2 group relative">
                      <input 
                        type="text" 
                        value={workflow.name}
                        onChange={(e) => setWorkflow(prev => ({ ...prev, name: e.target.value }))}
                        className="bg-transparent text-base font-bold text-white focus:outline-none focus:bg-gray-800/50 rounded px-2 py-1 transition-colors w-full border border-transparent focus:border-gray-700"
                        placeholder="未命名工作流"
                      />
                      <Pencil className="w-3 h-3 text-gray-600 opacity-0 group-hover:opacity-100 transition-opacity pointer-events-none absolute right-2" />
                  </div>
                  
                  {/* Description & Status */}
                  <div className="flex items-center gap-3 px-2">
                      <input 
                        type="text" 
                        value={workflow.description || ''}
                        onChange={(e) => setWorkflow(prev => ({ ...prev, description: e.target.value }))}
                        className="bg-transparent text-xs text-gray-400 focus:text-white focus:outline-none focus:bg-gray-800/50 rounded px-1 py-0.5 transition-colors flex-1 min-w-0 border border-transparent focus:border-gray-700"
                        placeholder="添加工作流描述..."
                      />
                      {isDirty ? (
                          <span className="text-[10px] text-yellow-500 flex items-center gap-1 font-medium flex-shrink-0">
                              <div className="w-1.5 h-1.5 rounded-full bg-yellow-500"></div>
                              未保存
                          </span>
                      ) : (
                          <span className="text-[10px] text-gray-500 flex items-center gap-1 flex-shrink-0">
                              <CheckCircle2 className="w-3 h-3" />
                              已保存
                          </span>
                      )}
                      <span className="text-[10px] text-gray-600 font-mono flex-shrink-0">ID: {workflow.id.slice(-6)}</span>
                  </div>
               </div>
               
               {/* Action Buttons */}
               <div className="flex items-center gap-1 border-l border-gray-700 pl-4 flex-shrink-0">
                  <button 
                      onClick={handleSave} 
                      className={`px-4 py-2 rounded text-xs font-medium transition-all flex items-center gap-1.5
                          ${isDirty 
                              ? 'bg-blue-600 hover:bg-blue-500 text-white shadow-lg shadow-blue-900/20' 
                              : 'bg-gray-800 text-gray-400 hover:text-white hover:bg-gray-700'}
                      `}
                      title="保存工作流 (Ctrl+S)"
                  >
                      <Save className="w-3.5 h-3.5" />
                      {isDirty ? '保存' : '已存'}
                  </button>
                  <button 
                      onClick={handleSaveAs} 
                      className="px-3 py-2 rounded text-xs font-medium transition-all flex items-center gap-1.5
                          bg-gray-800 text-gray-400 hover:text-white hover:bg-gray-700 border border-gray-700"
                      title="另存为新工作流"
                  >
                      <Copy className="w-3.5 h-3.5" />
                      另存为
                  </button>
               </div>
            </div>
          </div>

          {/* 第二行：添加节点按钮 */}
          <div className="h-12 border-t border-gray-800/50 flex items-center justify-center px-6" ref={toolbarRef}>
            <div className="flex items-center bg-gray-800 rounded-lg p-1.5 border border-gray-700 shadow-lg">
                <span className="text-[10px] text-gray-500 uppercase font-bold px-2">添加步骤:</span>
                <div className="w-px h-5 bg-gray-700 mx-1"></div>
                {renderAddButton('语言模型', 'llm', <Wand2 className="w-3.5 h-3.5 text-blue-400" />, 'text-blue-400')}
                <div className="w-px h-5 bg-gray-700 mx-1"></div>
                {renderAddButton('生图模型', 'image-gen', <ImageIcon className="w-3.5 h-3.5 text-pink-400" />, 'text-pink-400')}
                <div className="w-px h-5 bg-gray-700 mx-1"></div>
                {renderAddButton('生视模型', 'video-gen', <Video className="w-3.5 h-3.5 text-orange-400" />, 'text-orange-400')}
            </div>
          </div>
        </div>

        <div className="flex-1 overflow-y-auto p-8 relative">
           <div className="absolute left-1/2 top-8 bottom-8 w-0.5 bg-gray-800 -translate-x-1/2 -z-10"></div>
           
           <PipelineCanvas 
              nodes={workflow.nodes}
              selectedId={selectedNodeId}
              onSelect={setSelectedNodeId}
              onRemove={removeNode}
           />

           {workflow.nodes.length === 0 && (
             <div className="flex flex-col items-center justify-center h-full text-gray-500 space-y-4 animate-in fade-in zoom-in-95 duration-500">
                <div className="p-6 bg-gray-900/50 rounded-full border border-gray-800">
                    <Layers className="w-12 h-12 text-gray-600" />
                </div>
                <div className="text-center">
                    <h3 className="text-lg font-medium text-gray-300">工作流为空</h3>
                    <p className="text-sm text-gray-500 mt-1">请从顶部栏添加节点，或从下方快速开始</p>
                </div>
                
                <div className="flex gap-3 mt-4">
                    <button onClick={() => quickStartAdd('llm')} className="px-4 py-2 bg-gray-800 hover:bg-blue-900/30 border border-gray-700 hover:border-blue-500/50 rounded-lg text-sm text-gray-300 hover:text-blue-300 transition-all flex items-center gap-2">
                        <Wand2 className="w-4 h-4" /> 添加语言模型
                    </button>
                    <button onClick={() => quickStartAdd('image-gen')} className="px-4 py-2 bg-gray-800 hover:bg-pink-900/30 border border-gray-700 hover:border-pink-500/50 rounded-lg text-sm text-gray-300 hover:text-pink-300 transition-all flex items-center gap-2">
                        <ImageIcon className="w-4 h-4" /> 添加生图模型
                    </button>
                </div>
             </div>
           )}
        </div>
      </div>

      {/* 3. Right Panel: Config */}
      <div className="w-96 border-l border-gray-800 bg-gray-900/50 flex flex-col">
        <div className="p-4 border-b border-gray-800">
          <h2 className="font-semibold text-white flex items-center gap-2">
            <Settings className="w-4 h-4 text-gray-400" />
            步骤参数配置
          </h2>
        </div>

        <div className="flex-1 overflow-hidden p-0 relative">
          {selectedNode ? (
            <ConfigPanel 
              node={selectedNode} 
              workflowInputs={workflow.inputs}
              previousNodes={workflow.nodes.filter(n => workflow.nodes.indexOf(n) < workflow.nodes.findIndex(x => x.id === selectedNode.id))}
              onUpdate={(updates) => updateNode(selectedNode.id, updates)}
              onAddInput={addInput}
              onRemoveInput={removeInput}
            />
          ) : (
            <div className="flex flex-col items-center justify-center h-full text-gray-500 text-sm p-8">
              <Database className="w-12 h-12 mb-4 opacity-20" />
              <p>请在中间的工作流中</p>
              <p>点击一个步骤以配置参数。</p>
            </div>
          )}
        </div>
      </div>

      {showPreview && (
        <PreviewModal 
          workflow={workflow} 
          onClose={() => setShowPreview(false)} 
        />
      )}
    </div>
  );
};

export default App;