import React, { useState, useEffect, useRef } from 'react';
import { createPortal } from 'react-dom';
import { WorkflowNode, GlobalInput, Workflow, ModelParameterDef } from '../types';
import { AVAILABLE_MODELS } from '../constants';
import { Link2, Variable, Braces, ChevronDown, MonitorUp, Upload, Check, Info, Plus, Trash2, Sliders, Image as ImageIcon, ToggleLeft, ToggleRight, ArrowRightLeft, Maximize2 } from 'lucide-react';

interface Props {
  node: WorkflowNode;
  workflowInputs: GlobalInput[];
  previousNodes: WorkflowNode[];
  onUpdate: (updates: Partial<WorkflowNode>) => void;
  onAddInput: (input: GlobalInput) => void;
  onRemoveInput: (id: string) => void;
}

const ConfigPanel: React.FC<Props> = ({ node, workflowInputs, previousNodes, onUpdate, onAddInput, onRemoveInput }) => {
  const modelDef = AVAILABLE_MODELS.find(m => m.id === node.modelId);
  const compatibleModels = AVAILABLE_MODELS.filter(m => m.type === node.type);
  
  // Track specific input and its position for the fixed dropdown
  const [activeVariablePicker, setActiveVariablePicker] = useState<{
    key: string;
    rect: DOMRect;
  } | null>(null);
  
  const [dragOverKey, setDragOverKey] = useState<string | null>(null);
  
  const dropdownRef = useRef<HTMLDivElement>(null);

  // Close dropdown when clicking outside
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (activeVariablePicker) {
         const target = event.target as HTMLElement;
         // Allow clicking inside the dropdown
         if (!target.closest('.fixed-variable-picker')) {
             setActiveVariablePicker(null);
         }
      }
    };
    // Use capture phase to ensure we catch it before other handlers if needed, 
    // but bubbling (default) is usually fine. Using mousedown for better feel.
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, [activeVariablePicker]);
  
  const handleParamChange = (key: string, value: any) => {
    onUpdate({
      parameters: {
        ...node.parameters,
        [key]: value
      }
    });
    // Don't close immediately for text appends to allow multiple selections? 
    // No, usually select one and close is better UX.
    setActiveVariablePicker(null);
  };

  const handleTextAppend = (key: string, currentValue: string, variable: string) => {
    if (!variable) {
        handleParamChange(key, ''); // Clear
        return;
    }
    // If it's a replacement token (entire string is variable), just replace
    // Otherwise append
    if (currentValue === '') {
        handleParamChange(key, variable);
    } else {
        // Simple heuristic: if it doesn't end with space/newline, add space
        const separator = (currentValue.endsWith(' ') || currentValue.endsWith('\n')) ? '' : ' ';
        handleParamChange(key, currentValue + separator + variable);
    }
  };

  const handleDrop = (e: React.DragEvent, paramKey: string, paramType: string) => {
    e.preventDefault();
    setDragOverKey(null);
    const dataStr = e.dataTransfer.getData('application/flowforge-dnd');
    if (!dataStr) return;
    
    try {
        const data = JSON.parse(dataStr);
        let variableName = '';
        
        if (data.action === 'bind') {
            variableName = data.variable;
        } else if (data.action === 'create') {
            // Generate new input logic
            const baseVar = data.template.variableName || (data.template.type === 'image' ? 'image' : 'input');
            const uniqueSuffix = Date.now().toString().slice(-4);
            variableName = `${baseVar}_${uniqueSuffix}`;
            
            const newInput: GlobalInput = {
                id: `inp-${Date.now()}`,
                label: data.template.label || 'New Input',
                type: data.template.type || 'text',
                variableName: variableName,
                options: data.template.options,
                defaultValue: data.template.defaultValue
            };
            onAddInput(newInput);
        }
        
        const token = `{{user.${variableName}}}`;
        
        // Handle insertion
        // Check if field is array or string
        const currentVal = node.parameters[paramKey] ?? '';
        
        if (paramType === 'image-array') {
             // Add to array
             const arr = Array.isArray(currentVal) ? [...currentVal] : [];
             arr.push(token);
             handleParamChange(paramKey, arr);
        } else {
             // Replace or Append for string/text
             if (typeof currentVal === 'string' && currentVal.length > 0 && paramType === 'string') {
                 // Append logic similar to variable picker
                 const separator = (currentVal.endsWith(' ') || currentVal.endsWith('\n')) ? '' : ' ';
                 handleParamChange(paramKey, currentVal + separator + token);
             } else {
                 handleParamChange(paramKey, token);
             }
        }
        
    } catch (err) {
        console.error('Drop failed', err);
    }
  };

  const handleModelSwitch = (newModelId: string) => {
    const newModelDef = AVAILABLE_MODELS.find(m => m.id === newModelId);
    if (!newModelDef || newModelDef.id === node.modelId) return;

    // Logic to migrate parameters
    const newParams: Record<string, any> = {};
    
    // 1. Initialize with defaults from the new model
    newModelDef.params.forEach(p => {
        if (p.default !== undefined) newParams[p.key] = p.default;
    });

    // 2. Try to preserve existing values if keys match (e.g. 'prompt')
    Object.keys(node.parameters).forEach(key => {
        if (newModelDef.params.some(p => p.key === key)) {
            newParams[key] = node.parameters[key];
        }
    });

    onUpdate({
        modelId: newModelId,
        title: newModelDef.name, // Auto-update title
        parameters: newParams
    });
  };

  const handleFileUpload = (key: string, file: File | undefined) => {
    if (!file) return;
    const reader = new FileReader();
    reader.onload = (e) => {
        if (e.target?.result) {
            handleParamChange(key, e.target.result);
        }
    };
    reader.readAsDataURL(file);
  };

  // Helper to handle array updates (for image-array)
  const handleArrayChange = (key: string, index: number, value: any) => {
      const currentArray = Array.isArray(node.parameters[key]) ? [...node.parameters[key]] : [];
      currentArray[index] = value;
      handleParamChange(key, currentArray);
  };

  // Helper to handle array file uploads
  const handleArrayFileUpload = (key: string, index: number, file: File | undefined) => {
    if (!file) return;
    const reader = new FileReader();
    reader.onload = (e) => {
        if (e.target?.result) {
            handleArrayChange(key, index, e.target.result);
        }
    };
    reader.readAsDataURL(file);
  };

  const addItemToArray = (key: string) => {
      const currentArray = Array.isArray(node.parameters[key]) ? [...node.parameters[key]] : [];
      currentArray.push(''); // Add empty string placeholder
      handleParamChange(key, currentArray);
  };

  const removeItemFromArray = (key: string, index: number) => {
      const currentArray = Array.isArray(node.parameters[key]) ? [...node.parameters[key]] : [];
      currentArray.splice(index, 1);
      handleParamChange(key, currentArray);
  };

  const handlePromoteToInput = (param: ModelParameterDef) => {
      const varName = `${param.key}_${Date.now().toString().slice(-4)}`;
      // Map boolean params to boolean user inputs
      const inputType = param.type === 'boolean' ? 'boolean' 
                      : param.type === 'select' ? 'select' 
                      : param.type === 'number' || param.type === 'slider' ? 'number' 
                      : param.type === 'image' ? 'image' 
                      : 'text';

      const newUserInput: GlobalInput = {
          id: `inp-${Date.now()}`,
          label: `${node.title} - ${param.label}`, 
          type: inputType,
          variableName: varName,
          options: param.options,
          defaultValue: param.default,
          // 标记这个输入是由"设为用户输入"按钮创建的
          _createdByPromote: true,
          _linkedToNodeId: node.id,
          _linkedToParamKey: param.key
      };
      
      onAddInput(newUserInput);
      handleParamChange(param.key, `{{user.${varName}}}`);
  };

  // 取消关联时,如果是由"设为用户输入"创建的输入,则同时删除
  const handleUnlink = (param: ModelParameterDef, currentValue: string) => {
      // 清空参数值
      handleParamChange(param.key, param.default || '');
      
      // 如果是变量引用,检查是否需要删除对应的输入
      if (currentValue && currentValue.startsWith('{{user.')) {
          const varName = currentValue.replace('{{user.', '').replace('}}', '');
          const linkedInput = workflowInputs.find(i => i.variableName === varName);
          
          // 只删除由"设为用户输入"创建且关联到当前节点和参数的输入
          if (linkedInput && 
              (linkedInput as any)._createdByPromote && 
              (linkedInput as any)._linkedToNodeId === node.id &&
              (linkedInput as any)._linkedToParamKey === param.key) {
              onRemoveInput(linkedInput.id);
          }
      }
  };

  const getVariables = () => {
    const vars: { label: string; value: string; group: string }[] = [];
    workflowInputs.forEach(i => {
      vars.push({ label: `用户: ${i.label}`, value: `{{user.${i.variableName}}}`, group: 'User Input' });
    });
    previousNodes.forEach(n => {
      vars.push({ label: `上一步: ${n.title} 输出`, value: `{{node.${n.id}.output}}`, group: 'Pipeline' });
    });
    return vars;
  };

  const getImagePreviewSource = (value: string): string | null => {
      if (!value) return null;
      
      // 1. Direct Base64 or URL
      if (value.startsWith('data:image') || value.startsWith('http')) {
          return value;
      }

      // 2. Variable Mapping (Try to find default value)
      if (value.startsWith('{{user.')) {
          const varName = value.replace('{{user.', '').replace('}}', '');
          const input = workflowInputs.find(i => i.variableName === varName);
          // If the input has a default value that is an image, show it
          if (input?.defaultValue && (typeof input.defaultValue === 'string') && (input.defaultValue.startsWith('data:') || input.defaultValue.startsWith('http'))) {
              return input.defaultValue;
          }
      }

      return null;
  };

  const togglePicker = (e: React.MouseEvent, key: string) => {
      e.preventDefault();
      e.stopPropagation();
      
      if (activeVariablePicker?.key === key) {
          setActiveVariablePicker(null);
      } else {
          const rect = e.currentTarget.getBoundingClientRect();
          setActiveVariablePicker({ key, rect });
      }
  };
  
  const isLongText = (key: string, type: string) => {
      if (type !== 'string') return false;
      const lower = key.toLowerCase();
      // Identify prompt-like fields
      return lower.includes('prompt') || lower.includes('instruction') || lower.includes('script') || lower.includes('context') || lower.includes('content');
  };

  if (!modelDef) return <div>找不到模型定义</div>;

  // Render a Variable Picker Dropdown (Fixed Position)
  const renderVariableDropdown = (targetKey: string, onSelect: (val: string) => void) => {
      if (activeVariablePicker?.key !== targetKey) return null;

      const { rect } = activeVariablePicker;
      const top = rect.bottom + 4; // 4px gap
      // Align the right edge of dropdown with the right edge of the button
      const dropdownWidth = 260; 
      // Calculate left position (align right)
      // If we are close to right edge of screen, align right.
      // Since button is usually on right side of panel, align right of button to right of dropdown
      const left = rect.right - dropdownWidth;

      const dropdown = (
        <div 
            className="fixed-variable-picker fixed bg-gray-800 border border-gray-700 rounded-lg shadow-2xl z-[9999] overflow-hidden flex flex-col animate-in fade-in zoom-in-95 duration-100 ring-1 ring-white/10"
            style={{ top: `${top}px`, left: `${left}px`, width: `${dropdownWidth}px`, maxHeight: '320px' }}
            onClick={(e) => e.stopPropagation()} // Prevent close
        >
            <div className="px-3 py-2 text-[10px] font-bold text-gray-500 border-b border-gray-700 bg-gray-850 flex justify-between items-center">
                <span>插入变量 (INSERT VARIABLE)</span>
                <span className="text-[9px] bg-gray-700 px-1 rounded text-gray-400">ESC 关闭</span>
            </div>
            <div className="overflow-y-auto p-1 custom-scrollbar">
                {getVariables().length === 0 && (
                     <div className="p-3 text-center text-gray-500 text-xs">
                         暂无可用变量。<br/>请在左侧添加"用户输入"。
                     </div>
                )}
                {getVariables().map((v, i) => (
                    <button 
                        key={i} 
                        onClick={(e) => { e.stopPropagation(); onSelect(v.value); }}
                        className="w-full text-left px-2 py-2 text-xs text-gray-300 hover:bg-purple-900/30 hover:text-white rounded truncate flex items-center gap-2 group/item transition-colors"
                    >
                        <span className={`text-[9px] px-1.5 py-0.5 rounded uppercase font-bold w-12 text-center tracking-wider shrink-0 ${v.group === 'User Input' ? 'bg-indigo-900/50 text-indigo-300 border border-indigo-800' : 'bg-green-900/50 text-green-300 border border-green-800'}`}>
                            {v.group === 'User Input' ? '用户' : '上一步'}
                        </span>
                        <span className="truncate flex-1 font-mono text-[11px]">{v.label}</span>
                    </button>
                ))}
                
                <div className="h-px bg-gray-700 my-1"></div>
                
                {/* Clean option */}
                <button 
                    onClick={(e) => { e.stopPropagation(); handleParamChange(targetKey, ''); }}
                    className="w-full text-left px-2 py-2 text-xs text-red-400 hover:bg-red-900/20 rounded transition-colors flex items-center gap-2"
                >
                    <Trash2 className="w-3 h-3" />
                    清除内容 (Clear)
                </button>
            </div>
        </div>
      );
      
      // Use Portal to render dropdown at document.body level
      return createPortal(dropdown, document.body);
  };

  // Safe wrapper for rendering params
  const renderParamField = (param: ModelParameterDef) => {
    try {
        const currentValue = node.parameters[param.key] ?? (param.default ?? '');
        const isMapped = typeof currentValue === 'string' && currentValue.startsWith('{{') && currentValue.endsWith('}}') && !currentValue.includes(' ');
        const pickerKey = param.key;
        const isDragOver = dragOverKey === param.key;

        // --- Header (Label + Promote Button) ---
        const header = (
            <div className="flex items-start justify-between mb-2 gap-3">
                <div className="flex items-center gap-1.5 flex-1 min-w-0">
                    <label className="text-sm font-medium text-gray-300 truncate">
                        {param.label}
                        {param.required && <span className="text-red-400 ml-1">*</span>}
                    </label>
                    {param.description && (
                        <div className="group relative flex-shrink-0">
                             <Info className="w-3 h-3 text-gray-500 cursor-help" />
                             <div className="absolute left-0 bottom-full mb-2 w-56 p-2 bg-black/90 backdrop-blur border border-gray-700 rounded text-[10px] text-gray-300 hidden group-hover:block z-50 shadow-lg">
                                 {param.description}
                             </div>
                        </div>
                    )}
                </div>
                
                <div className="flex items-center gap-2 flex-shrink-0">
                    {/* Promote Button */}
                    {!isMapped && param.type !== 'image-array' && (
                        <button 
                            onClick={() => handlePromoteToInput(param)}
                            className="text-[10px] bg-gray-800 hover:bg-purple-900/50 hover:text-purple-300 text-gray-400 px-2 py-1 rounded border border-gray-700 flex items-center gap-1 transition-all whitespace-nowrap"
                            title="自动创建一个对应的用户输入组件并关联"
                        >
                            <MonitorUp className="w-3 h-3" />
                            <span className="hidden sm:inline">设为用户输入</span>
                            <span className="sm:hidden">用户输入</span>
                        </button>
                    )}
                    
                    {/* Mapping Status */}
                    {isMapped && (
                        <button 
                            onClick={() => handleUnlink(param, currentValue as string)}
                            className="text-[10px] bg-purple-500/20 hover:bg-red-500/20 text-purple-300 hover:text-red-300 px-1.5 py-0.5 rounded flex items-center gap-1 transition-colors border border-purple-500/30 whitespace-nowrap"
                        >
                            <Link2 className="w-3 h-3" /> 已关联
                        </button>
                    )}
                </div>
            </div>
        );

        // --- Render Body based on Type ---
        let body = null;

        // 1. Image Array (Multi-Ref)
        if (param.type === 'image-array') {
            const arr = Array.isArray(currentValue) ? currentValue : [];
            body = (
                <div className="space-y-2">
                    {arr.map((val: string, idx: number) => {
                        const itemIsMapped = val.startsWith('{{');
                        const itemPickerKey = `${param.key}_${idx}`;
                        const previewSrc = getImagePreviewSource(val);
                        
                        return (
                            <div key={idx} className="bg-gray-950 p-2 rounded border border-gray-800 animate-in fade-in slide-in-from-bottom-2 duration-300 relative group/item">
                                <div className="flex items-center gap-2 relative mb-2">
                                    <div className="flex-1 relative flex items-center">
                                        <input 
                                            type="text"
                                            value={val}
                                            onChange={(e) => handleArrayChange(param.key, idx, e.target.value)}
                                            placeholder="图片URL 或 关联变量..."
                                            className={`w-full bg-gray-900 border rounded-md py-2 px-3 text-xs text-white focus:ring-1 focus:ring-purple-500 outline-none
                                                ${itemIsMapped ? 'border-purple-500/50 text-purple-300 font-mono pl-7' : 'border-gray-700'}
                                                pr-16
                                            `}
                                        />
                                        {itemIsMapped ? (
                                            <Link2 className="absolute left-2 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-purple-500" />
                                        ) : (
                                            <ImageIcon className="absolute left-2 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-gray-600" />
                                        )}

                                        <div className="absolute right-1 top-1/2 -translate-y-1/2 flex items-center gap-0.5">
                                            {/* Upload Button */}
                                            <label className="p-1.5 hover:bg-gray-800 rounded text-gray-500 hover:text-white cursor-pointer transition-colors" title="上传本地图片">
                                                <input 
                                                    type="file" 
                                                    accept="image/*" 
                                                    className="hidden" 
                                                    onChange={(e: React.ChangeEvent<HTMLInputElement>) => {
                                                        if (e.target.files && e.target.files[0]) {
                                                            handleArrayFileUpload(param.key, idx, e.target.files[0]);
                                                        }
                                                    }}
                                                />
                                                <Upload className="w-3.5 h-3.5" />
                                            </label>

                                            {/* Variable Picker Trigger */}
                                            <button 
                                                onClick={(e) => togglePicker(e, itemPickerKey)}
                                                className={`p-1.5 rounded hover:bg-gray-800 text-gray-500 hover:text-white transition-colors ${activeVariablePicker?.key === itemPickerKey ? 'text-white bg-gray-800' : ''}`}
                                                title="选择变量"
                                            >
                                                <Variable className="w-3.5 h-3.5" />
                                            </button>
                                        </div>
                                         {renderVariableDropdown(itemPickerKey, (v) => handleArrayChange(param.key, idx, v))}
                                    </div>
                                    <button onClick={() => removeItemFromArray(param.key, idx)} className="p-2 text-gray-500 hover:text-red-400 bg-gray-900 hover:bg-red-900/20 rounded border border-gray-800 transition-colors">
                                        <Trash2 className="w-3.5 h-3.5" />
                                    </button>
                                </div>
                                {/* Preview Thumbnail */}
                                {previewSrc && (
                                    <div className="w-full h-24 bg-gray-900 rounded overflow-hidden border border-gray-800 flex items-center justify-center relative group">
                                         <img src={previewSrc} alt="Preview" className="h-full object-contain" />
                                         {itemIsMapped && <div className="absolute top-1 right-1 bg-purple-600/80 text-[10px] text-white px-1 rounded">变量预览</div>}
                                    </div>
                                )}
                            </div>
                        );
                    })}
                    
                    {/* Unified Add Button */}
                    <button 
                        onClick={() => addItemToArray(param.key)} 
                        className="w-full py-2.5 border border-dashed border-gray-700 rounded-lg hover:border-purple-500/50 hover:bg-purple-900/10 text-xs text-gray-400 hover:text-purple-300 flex items-center justify-center gap-2 transition-all group"
                    >
                        <Plus className="w-3.5 h-3.5 group-hover:scale-110 transition-transform" /> 
                        添加参考项 (Add Reference)
                    </button>
                </div>
            );
        }
        
        // 2. Slider (Numeric Range)
        else if (param.type === 'slider' && !isMapped) {
            body = (
                <div className="bg-gray-950 border border-gray-700 rounded-md p-3">
                    <div className="flex items-center justify-between mb-2">
                         <span className="text-xs text-gray-500 font-mono">{param.min}</span>
                         <span className="text-sm font-bold text-blue-400 font-mono">{currentValue}</span>
                         <span className="text-xs text-gray-500 font-mono">{param.max}</span>
                    </div>
                    <input 
                        type="range"
                        min={param.min}
                        max={param.max}
                        step={param.step || 1}
                        value={Number(currentValue)}
                        onChange={(e) => handleParamChange(param.key, Number(e.target.value))}
                        className="w-full h-1.5 bg-gray-700 rounded-lg appearance-none cursor-pointer accent-blue-500 hover:accent-blue-400"
                    />
                    <div className="mt-2 text-right">
                         <button 
                             onClick={(e) => togglePicker(e, pickerKey)}
                             className="text-[10px] text-gray-500 hover:text-white underline decoration-dashed"
                         >
                             使用变量覆盖
                         </button>
                         {renderVariableDropdown(pickerKey, (v) => handleParamChange(param.key, v))}
                    </div>
                </div>
            );
        }
        
        // 3. Boolean (Toggle)
        else if (param.type === 'boolean' && !isMapped) {
            const isChecked = Boolean(currentValue);
            body = (
                <div className="flex items-center justify-between bg-gray-950 border border-gray-700 rounded-md p-3 relative">
                    <span className="text-xs text-gray-400">{isChecked ? '已开启 (True)' : '已关闭 (False)'}</span>
                    <button 
                        onClick={() => handleParamChange(param.key, !isChecked)}
                        className={`transition-colors ${isChecked ? 'text-green-400' : 'text-gray-600'}`}
                    >
                        {isChecked ? <ToggleRight className="w-8 h-8" /> : <ToggleLeft className="w-8 h-8" />}
                    </button>
                     {/* Variable Override Option */}
                     <div className="absolute right-14">
                         <div className="relative group/boolvar">
                             <button 
                                 onClick={(e) => togglePicker(e, pickerKey)}
                                 className={`p-1 rounded text-gray-600 hover:text-white ${activeVariablePicker?.key === pickerKey ? 'bg-gray-800 text-white' : ''}`}
                                 title="使用变量"
                             >
                                 <Variable className="w-3 h-3" />
                             </button>
                             {renderVariableDropdown(pickerKey, (v) => handleParamChange(param.key, v))}
                         </div>
                     </div>
                </div>
            );
        }

        // 4. Select (Enum)
        else if (param.type === 'select' && !isMapped) {
            body = (
                <div className="relative">
                    <select 
                        value={currentValue}
                        onChange={(e) => handleParamChange(param.key, e.target.value)}
                        className="w-full bg-gray-950 border border-gray-700 rounded-md py-2 px-3 text-sm text-white focus:ring-1 focus:ring-purple-500 outline-none appearance-none"
                    >
                        {param.options?.map(opt => <option key={opt} value={opt}>{opt}</option>)}
                    </select>
                    <ChevronDown className="absolute right-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-500 pointer-events-none" />
                </div>
            );
        }

        // 5. Default (Text, Number, Image-Single, TextArea)
        else {
             const previewSrc = param.type === 'image' ? getImagePreviewSource(currentValue) : null;
             const useTextArea = isLongText(param.key, param.type);

             body = (
                <div className="relative flex flex-col gap-2">
                     {/* Visual UI for Image parameters when not mapped */}
                     {param.type === 'image' && !isMapped && (
                         <div className="flex gap-2 mb-1">
                             <label className="flex-1 py-2 border border-dashed border-gray-600 rounded bg-gray-900/50 text-gray-400 text-xs hover:border-gray-500 hover:text-gray-300 flex flex-col items-center justify-center gap-1 cursor-pointer transition-colors group">
                                 <input 
                                     type="file" 
                                     accept="image/*" 
                                     className="hidden" 
                                     onChange={(e: React.ChangeEvent<HTMLInputElement>) => {
                                        const file = e.target.files?.[0];
                                        if (file) handleFileUpload(param.key, file);
                                     }}
                                 />
                                 <Upload className="w-4 h-4" />
                                 <span>
                                     {typeof currentValue === 'string' && currentValue.startsWith('data:') 
                                         ? '已选择图片 (点击更换)' 
                                         : '上传内置图片'}
                                 </span>
                             </label>
                         </div>
                     )}

                    <div className="relative">
                        {useTextArea ? (
                             <textarea
                                value={currentValue}
                                onChange={(e) => handleParamChange(param.key, e.target.value)}
                                placeholder="支持输入变量 {{user.name}} ..."
                                className={`w-full bg-gray-950 border rounded-md py-2 px-3 text-sm text-white focus:ring-1 focus:ring-purple-500 outline-none min-h-[100px] resize-y
                                    ${isMapped ? 'border-purple-500/50 text-purple-300 font-mono text-xs pl-8' : 'border-gray-700'}
                                    pr-8
                                `}
                             />
                        ) : (
                            <input 
                                type={param.type === 'number' && !isMapped ? 'number' : 'text'}
                                value={currentValue}
                                onChange={(e) => handleParamChange(param.key, e.target.value)}
                                placeholder={param.type === 'image' && !isMapped ? "或输入图片URL..." : ""}
                                className={`w-full bg-gray-950 border rounded-md py-2 px-3 text-sm text-white focus:ring-1 focus:ring-purple-500 outline-none
                                    ${isMapped ? 'border-purple-500/50 text-purple-300 font-mono text-xs pl-8' : 'border-gray-700'}
                                    pr-8
                                `}
                            />
                        )}
                        
                        {isMapped && <Link2 className="absolute left-2.5 top-3 w-3.5 h-3.5 text-purple-500" />}
                        
                        {/* Variable Picker Toggle - Positioned differently for TextArea vs Input */}
                        <div className={`absolute right-1 ${useTextArea ? 'top-2' : 'top-1/2 -translate-y-1/2'}`}>
                            <button 
                                onClick={(e) => togglePicker(e, pickerKey)}
                                className={`p-1.5 rounded text-gray-500 hover:text-white transition-colors ${activeVariablePicker?.key === pickerKey ? 'bg-gray-800 text-white shadow-sm ring-1 ring-gray-600' : 'hover:bg-gray-800'}`}
                                title="插入变量"
                            >
                                <Variable className="w-3.5 h-3.5" />
                            </button>
                            {renderVariableDropdown(pickerKey, (v) => {
                                // For Text/TextArea, support Appending/Insertion
                                if (param.type === 'string') {
                                    handleTextAppend(param.key, String(currentValue), v);
                                } else {
                                    handleParamChange(param.key, v);
                                }
                            })}
                        </div>
                    </div>

                    {/* Image Preview for Single Image type */}
                    {param.type === 'image' && previewSrc && (
                        <div className="mt-1 w-full h-32 bg-gray-900 rounded border border-gray-800 flex items-center justify-center relative overflow-hidden">
                            <img src={previewSrc} alt="Preview" className="h-full object-contain" />
                            {isMapped && <div className="absolute top-1 right-1 bg-purple-600/80 text-[10px] text-white px-1 rounded">变量预览</div>}
                        </div>
                    )}
                </div>
             );
        }

        return (
            <div 
                key={param.key} 
                className={`space-y-1.5 p-3 rounded-lg border transition-all duration-200
                    ${isDragOver ? 'border-purple-500 bg-purple-900/20 shadow-[0_0_15px_rgba(168,85,247,0.3)] scale-[1.01]' : 'border-gray-800 bg-gray-900/30 hover:border-gray-700'}
                `}
                onDragOver={(e) => { e.preventDefault(); setDragOverKey(param.key); }}
                onDragLeave={() => setDragOverKey(null)}
                onDrop={(e) => handleDrop(e, param.key, param.type)}
            >
                {header}
                {body}
            </div>
        );

    } catch (err) {
        console.error("Config render error", err);
        return <div key={param.key} className="text-red-500 text-xs p-2">渲染参数 {param.label} 时出错</div>;
    }
  };

  return (
    <div className="flex flex-col h-full" ref={dropdownRef}>
      <div className="p-4 bg-gray-900 border-b border-gray-800">
        <label className="text-xs text-gray-500 font-bold uppercase">步骤名称 (Step Name)</label>
        <input 
          type="text"
          value={node.title}
          onChange={(e) => onUpdate({ title: e.target.value })}
          className="w-full bg-transparent text-lg font-semibold text-white focus:outline-none focus:border-b border-gray-700 pb-1 mt-1"
        />
        
        {/* Model Switcher */}
        <div className="mt-3 flex items-center gap-2 text-xs bg-gray-800 p-2 rounded border border-gray-700">
            <ArrowRightLeft className="w-3.5 h-3.5 text-gray-400" />
            <span className="text-gray-400 whitespace-nowrap">底层模型:</span>
            <div className="flex-1 relative">
                <select 
                    value={node.modelId}
                    onChange={(e) => handleModelSwitch(e.target.value)}
                    className="w-full bg-transparent text-blue-300 font-medium outline-none appearance-none pr-4 cursor-pointer"
                >
                    {compatibleModels.map(m => (
                        <option key={m.id} value={m.id} className="bg-gray-800 text-white">
                            {m.name}
                        </option>
                    ))}
                </select>
                <ChevronDown className="absolute right-0 top-1/2 -translate-y-1/2 w-3 h-3 text-blue-400 pointer-events-none" />
            </div>
        </div>
      </div>

      <div 
        className="flex-1 overflow-y-auto p-4 space-y-6"
        onScroll={() => setActiveVariablePicker(null)} // Close dropdown on scroll
      >
        {modelDef.params.map(renderParamField)}
      </div>
    </div>
  );
};

export default ConfigPanel;