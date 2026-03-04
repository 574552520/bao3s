import React, { useState, useEffect, useRef } from 'react';
import { Workflow, WorkflowNode, NodeType } from '../types';
import { X, Play, Loader2, Image, Film, FileText, Terminal, Upload, AlertCircle, Wifi, WifiOff, ChevronDown, Video } from 'lucide-react';

interface Props {
  workflow: Workflow;
  onClose: () => void;
}

// Helper for polling delay
const sleep = (ms: number) => new Promise(resolve => setTimeout(resolve, ms));

const PreviewModal: React.FC<Props> = ({ workflow, onClose }) => {
  const [userValues, setUserValues] = useState<Record<string, any>>({});
  const [isRunning, setIsRunning] = useState(false);
  const [logs, setLogs] = useState<string[]>([]);
  const [results, setResults] = useState<any[]>([]);
  
  // Filter exposed inputs for the UI
  const visibleInputs = workflow.inputs.filter(i => i.isExposed !== false);

  // 滚动日志到底部
  const logEndRef = useRef<HTMLDivElement>(null);
  useEffect(() => {
    logEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [logs]);

  // Initialize default values (Include ALL inputs, even hidden ones, so the backend has data)
  useEffect(() => {
    const defaults: Record<string, any> = {};
    workflow.inputs.forEach(inp => {
        if (inp.defaultValue) defaults[inp.variableName] = inp.defaultValue;
        else if (inp.type === 'select' && inp.options?.length) defaults[inp.variableName] = inp.options[0];
    });
    setUserValues(defaults);
  }, [workflow]);

  const handleInputChange = (variableName: string, value: any) => {
    setUserValues(prev => ({ ...prev, [variableName]: value }));
  };

  const handleImageUpload = (variableName: string, file: File | undefined) => {
    if (!file) return;
    const reader = new FileReader();
    reader.onload = (e) => {
        if (e.target?.result) {
            handleInputChange(variableName, e.target.result);
        }
    };
    reader.readAsDataURL(file);
  };

  // --- Real Execution Logic ---

  const addLog = (msg: string, type: 'info' | 'error' | 'success' | 'warning' = 'info') => {
    const time = new Date().toLocaleTimeString();
    setLogs(prev => [...prev, JSON.stringify({ time, msg, type })]);
  };

  const resolveParam = (value: any, context: any): any => {
    if (typeof value !== 'string') return value;
    // Simple variable replacement {{user.name}}
    return value.replace(/\{\{(.*?)\}\}/g, (_, path) => {
        const parts = path.trim().split('.');
        let current = context;
        for (const part of parts) {
            current = current?.[part];
        }
        return current !== undefined ? current : `{{${path}}}`; // Keep original if undefined
    });
  };

  const executeNode = async (node: WorkflowNode, context: any) => {
      addLog(`正在准备节点: ${node.title} (${node.modelId})...`, 'info');

      // 1. Resolve Parameters
      const resolvedParams: Record<string, any> = {};
      for (const [key, val] of Object.entries(node.parameters)) {
          if (Array.isArray(val)) {
              resolvedParams[key] = val.map(item => resolveParam(item, context));
          } else {
              resolvedParams[key] = resolveParam(val, context);
          }
      }

      // 2. Extract Config (API Key, Base URL)
      // 优先使用节点内配置，如果没有则尝试从用户输入中寻找名为 api_key 或 base_url 的变量（如果有的话）
      const apiKey = resolvedParams['api_key'] || context.user['api_key'] || ''; 
      const baseUrl = (resolvedParams['base_url'] || context.user['base_url'] || 'https://api.openai.com').replace(/\/+$/, ''); // Remove trailing slash

      if (!apiKey) {
          throw new Error(`缺少 API Key。请在节点参数中配置 'api_key'，或在用户输入中添加 'api_key' 变量。`);
      }

      // Clean params to send to API (remove internal config keys)
      const apiParams = { ...resolvedParams };
      delete apiParams['api_key'];
      delete apiParams['base_url'];
      delete apiParams['system_instruction']; // standardized below
      delete apiParams['prompt']; // standardized below
      delete apiParams['image_urls']; // handled manually
      // Remove specific params that are handled manually for Gemini Image
      if (node.modelId === 'gemini-3-pro-image-preview') {
          delete apiParams['reference_images'];
          delete apiParams['mask_image'];
          delete apiParams['image_size'];
          delete apiParams['aspect_ratio'];
          delete apiParams['person_generation'];
          delete apiParams['number_of_images'];
          delete apiParams['safety_filter_level'];
      }
      
      // Note: We keep params like 'google_search', 'thinking_budget' in apiParams to pass them through 
      // as top-level parameters, which many proxies support.

      // 3. Construct Request based on Node Type
      let url = '';
      let body: any = {};
      let headers: Record<string, string> = {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${apiKey}`
      };

      if (node.modelId === 'gemini-3-pro-image-preview') {
          // --- Gemini 3.0 Pro Image (Native Format) ---
          url = `${baseUrl}/v1beta/models/${node.modelId}:generateContent`;

          const parts: any[] = [{ text: resolvedParams['prompt'] }];
          
          // Handle Reference Images (Array) for editing/control
          const refImages = resolvedParams['reference_images'];
          if (Array.isArray(refImages)) {
              refImages.forEach((img: string) => {
                  if (typeof img === 'string') {
                      const match = img.match(/^data:([^;]+);base64,(.+)$/);
                      if (match) {
                          parts.push({
                              inlineData: {
                                  mimeType: match[1],
                                  data: match[2]
                              }
                          });
                      }
                  }
              });
          }

          // Handle Mask Image
          if (resolvedParams['mask_image']) {
               const match = resolvedParams['mask_image'].match(/^data:([^;]+);base64,(.+)$/);
               if (match) {
                   parts.push({
                       inlineData: { mimeType: match[1], data: match[2] }
                   });
               }
          }

          body = {
              contents: [{ parts }],
              generationConfig: {
                  candidateCount: resolvedParams['number_of_images'] || 1,
                  imageConfig: {
                      aspectRatio: resolvedParams['aspect_ratio'],
                      imageSize: resolvedParams['image_size'],
                      personGeneration: resolvedParams['person_generation']
                  },
                  safetySettings: [
                       { category: "HARM_CATEGORY_HARASSMENT", threshold: (resolvedParams['safety_filter_level'] || "BLOCK_MEDIUM_AND_ABOVE").toUpperCase() },
                       { category: "HARM_CATEGORY_HATE_SPEECH", threshold: (resolvedParams['safety_filter_level'] || "BLOCK_MEDIUM_AND_ABOVE").toUpperCase() },
                       { category: "HARM_CATEGORY_SEXUALLY_EXPLICIT", threshold: (resolvedParams['safety_filter_level'] || "BLOCK_MEDIUM_AND_ABOVE").toUpperCase() },
                       { category: "HARM_CATEGORY_DANGEROUS_CONTENT", threshold: (resolvedParams['safety_filter_level'] || "BLOCK_MEDIUM_AND_ABOVE").toUpperCase() }
                  ]
              }
          };

      } else if (node.modelId === 'veo_3_1-fast') {
          // --- Lingke Veo 3.1 Fast (Special Endpoint) ---
          url = `${baseUrl}/v1/video/create`;

          // Construct images array [StartFrame, EndFrame]
          const images: string[] = [];
          
          // Start Frame
          const startImg = resolvedParams['image_url'] || resolvedParams['imageInput'];
          if (startImg && typeof startImg === 'string' && startImg.length > 0) {
              images.push(startImg);
              addLog('已添加首帧参考图', 'info');
          }
          
          // End Frame
          const endImg = resolvedParams['last_frame_image'];
          if (endImg && typeof endImg === 'string' && endImg.length > 0) {
              images.push(endImg);
              addLog('已添加尾帧参考图', 'info');
          }

          body = {
              model: 'veo_3_1-fast', // Explicitly hardcoded as requested
              prompt: resolvedParams['prompt'],
              images: images,
              enhance_prompt: true,
              enable_upsample: true,
              aspect_ratio: resolvedParams['aspect_ratio'] || '16:9'
          };
          
          // No FormData, simple JSON

      } else if (node.type === 'llm') {
          // --- OpenAI Compatible Format ---
          url = `${baseUrl}/v1/chat/completions`;
          
          const messages = [];
          if (resolvedParams['system_instruction']) {
              messages.push({ role: 'system', content: resolvedParams['system_instruction'] });
          }
          const promptContent: any[] = [{ type: 'text', text: resolvedParams['prompt'] }];
          
          if (Array.isArray(resolvedParams['image_urls'])) {
                  resolvedParams['image_urls'].forEach((imgUrl: string) => {
                      const cleanUrl = imgUrl?.trim();
                      if (cleanUrl) {
                          promptContent.push({ 
                              type: 'image_url', 
                              image_url: { 
                                  url: cleanUrl,
                                  detail: "auto"
                              } 
                          });
                      }
                  });
              }

          messages.push({ role: 'user', content: promptContent });

          body = {
              model: node.modelId,
              messages: messages,
              stream: false,
              ...apiParams 
          };

      } else if (node.type === 'image-gen') {
          // Standard OpenAI Image Generation Format
          url = `${baseUrl}/v1/images/generations`;
          
          body = {
              model: node.modelId,
              prompt: resolvedParams['prompt'],
              n: resolvedParams['number_of_images'] || 1,
              size: resolvedParams['image_size'] || resolvedParams['raw_resolution'] || '1024x1024',
              response_format: 'url',
              ...apiParams 
          };

      } else if (node.type === 'video-gen') {
          // Video Generation - use api_path and model if provided
          const apiPath = resolvedParams['api_path'] || '/v1/video/generations';
          const modelName = resolvedParams['model'] || node.modelId;
          url = `${baseUrl}${apiPath}`; 
          body = {
              model: modelName,
              prompt: resolvedParams['prompt'],
              ...apiParams
          };
          // Remove api_path from body as it's not an API parameter
          delete body['api_path'];
      }

      addLog(`API 请求地址: ${url}`, 'info');
      
      // Log body preview
      let logBody = JSON.parse(JSON.stringify(body));
      const truncateLongStrings = (obj: any) => {
          for (const key in obj) {
              if (typeof obj[key] === 'string' && obj[key].length > 200) {
                  obj[key] = obj[key].substring(0, 50) + `...[${obj[key].length} chars]...`;
              } else if (typeof obj[key] === 'object' && obj[key] !== null) {
                  truncateLongStrings(obj[key]);
              }
          }
      };
      truncateLongStrings(logBody);

      addLog(`API 请求参数 (预览): ${JSON.stringify(logBody, null, 2)}`, 'info');

      // 4. Perform Fetch
      const response = await fetch(url, {
          method: 'POST',
          headers: headers,
          body: JSON.stringify(body)
      });

      if (!response.ok) {
          const errorText = await response.text();
          try {
              const errorJson = JSON.parse(errorText);
              addLog(`API 错误详情: ${JSON.stringify(errorJson, null, 2)}`, 'error');
              throw new Error(`API 请求失败 [${response.status}]: ${errorJson.error?.message || errorText}`);
          } catch {
               throw new Error(`API 请求失败 [${response.status}]: ${errorText}`);
          }
      }

      const data = await response.json();
      addLog(`API 响应成功 (Raw): ${JSON.stringify(data).substring(0, 200)}...`, 'success');

      // 5. Parse Output
      let outputContent: any = null;

      if (node.modelId === 'gemini-3-pro-image-preview') {
          const part = data.candidates?.[0]?.content?.parts?.[0];
          if (part?.inlineData) {
              outputContent = `data:${part.inlineData.mimeType};base64,${part.inlineData.data}`;
          } else if (part?.text) {
              outputContent = part.text;
          }
      } 
      // --- Special Polling Logic for Veo ---
      else if (node.modelId === 'veo_3_1-fast') {
          // Unified Video Format Polling
          if (data.id) {
              addLog(`任务已提交 (ID: ${data.id})，开始轮询结果 (超时设置: 10分钟)...`, 'info');
              const taskId = data.id;
              let attempts = 0;
              const maxAttempts = 120; // 120 * 5s = 600s = 10 minutes max
              
              while (attempts < maxAttempts) {
                  await sleep(5000); // Poll every 5 seconds
                  attempts++;
                  
                  try {
                      // Unified Query Endpoint: GET /v1/video/query?id={id}
                      const pollUrl = `${baseUrl}/v1/video/query?id=${taskId}`;
                      const pollRes = await fetch(pollUrl, {
                          method: 'GET',
                          headers: { 
                              'Content-Type': 'application/json',
                              'Authorization': `Bearer ${apiKey}`,
                              'Accept': 'application/json'
                          }
                      });
                      
                      if (pollRes.ok) {
                          const pollData = await pollRes.json();
                          // Handle status (usually 'pending', 'processing', 'completed', 'success')
                          const status = (pollData.status || pollData.state || '').toUpperCase();
                          
                          if (attempts % 4 === 0) {
                              addLog(`任务处理中... [${status}] (${attempts * 5}s)`, 'info');
                          }
                          
                          if (status === 'COMPLETED' || status === 'SUCCEEDED' || status === 'SUCCESS') {
                              // Success! Extract URL from root 'video_url' based on spec
                              outputContent = pollData.video_url || pollData.url || pollData.output;
                              
                              if (!outputContent && pollData.output?.video) {
                                  outputContent = pollData.output.video;
                              }

                              addLog(`任务完成! URL: ${outputContent}`, 'success');
                              break;
                          } else if (status === 'FAILED' || status === 'FAIL') {
                              throw new Error(`视频生成任务失败: ${JSON.stringify(pollData)}`);
                          }
                      } else {
                          // Polling request failed (network error or 4xx/5xx)
                           console.warn(`Polling failed: ${pollRes.status}`);
                      }
                  } catch (err: any) {
                      console.warn('Poll error:', err);
                  }
              }
              
              if (!outputContent) {
                  throw new Error(`视频生成超时 (${maxAttempts * 5}秒)。请检查后台记录或尝试更简单的提示词。`);
              }
          } else {
               outputContent = data.output || data.data?.[0]?.url || data.url;
          }

      } else if (node.type === 'llm') {
          outputContent = data.choices?.[0]?.message?.content;
          if (!outputContent && data.candidates?.[0]?.content?.parts?.[0]?.text) {
               outputContent = data.candidates[0].content.parts[0].text;
          }

      } else if (node.type === 'image-gen') {
          outputContent = data.data?.[0]?.url || data.data?.[0]?.b64_json;
          if (!outputContent && Array.isArray(data.output)) {
              outputContent = data.output[0];
          }
      } else if (node.type === 'video-gen') {
          // Fallback for other video models
          outputContent = data.data?.[0]?.url || data.output || data.id; 
          if (!String(outputContent).startsWith('http') && !String(outputContent).startsWith('data:')) {
             addLog(`注意: 视频生成可能返回了任务ID: ${outputContent}。当前预览暂不支持异步轮询。`, 'warning');
          }
      }

      if (!outputContent) {
          outputContent = JSON.stringify(data); // Fallback
          addLog('无法解析标准输出字段，使用原始 JSON 作为输出。', 'warning');
      }

      return outputContent;
  };

  const executeWorkflow = async () => {
    if (isRunning) return;
    setIsRunning(true);
    setLogs([]);
    setResults([]);
    
    addLog(`=== 开始工作流: ${workflow.name} ===`, 'info');
    
    // Initial Context
    const context: Record<string, any> = {
        user: { ...userValues },
        node: {}
    };

    try {
        for (const node of workflow.nodes) {
            // Execution
            try {
                const output = await executeNode(node, context);
                
                // Save context
                context.node[node.id] = { output };
                
                // Add to visual results
                setResults(prev => [...prev, { 
                    nodeTitle: node.title, 
                    type: node.type, 
                    output: output 
                }]);
                
            } catch (nodeError: any) {
                addLog(`节点 [${node.title}] 执行出错: ${nodeError.message}`, 'error');
                throw nodeError; // Stop workflow on error
            }
        }
        addLog(`=== 工作流执行完成 ===`, 'success');

    } catch (e: any) {
        addLog(`工作流异常终止。`, 'error');
    } finally {
        setIsRunning(false);
    }
  };

  const parseLog = (logStr: string) => {
      try {
          return JSON.parse(logStr);
      } catch {
          return { time: '', msg: logStr, type: 'info' };
      }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/90 backdrop-blur-sm p-4 animate-in fade-in duration-200">
      <div className="bg-gray-900 border border-gray-700 w-full max-w-6xl h-[90vh] rounded-2xl shadow-2xl flex overflow-hidden flex-col md:flex-row">
        
        {/* Left: User App Interface */}
        <div className="w-full md:w-1/3 border-r border-gray-800 bg-gray-950 flex flex-col min-h-[300px]">
            <div className="p-4 border-b border-gray-800 flex justify-between items-center bg-gray-900/50">
                <h3 className="font-semibold text-white flex items-center gap-2">
                    <Play className="w-4 h-4 text-purple-400" /> 应用界面
                </h3>
                <div className="flex items-center gap-2">
                     <span className="text-[10px] bg-blue-900/30 text-blue-300 px-2 py-0.5 rounded border border-blue-800">
                        Preview Mode
                     </span>
                </div>
            </div>
            
            <div className="flex-1 p-6 space-y-6 overflow-y-auto custom-scrollbar">
                <div className="space-y-1">
                    <h1 className="text-xl font-bold text-white tracking-tight">{workflow.name}</h1>
                    <p className="text-sm text-gray-400">{workflow.description}</p>
                </div>

                {/* TEMPLATE PREVIEW VIDEO SECTION */}
                {workflow.previewVideoUrl && (
                    <div className="rounded-xl overflow-hidden border border-gray-800 bg-black/50 shadow-lg relative group">
                        <div className="absolute top-2 left-2 bg-black/60 backdrop-blur text-white text-[10px] px-2 py-0.5 rounded z-10 flex items-center gap-1">
                            <Video className="w-3 h-3 text-orange-400" />
                            <span>模板效果演示</span>
                        </div>
                        <video 
                            src={workflow.previewVideoUrl} 
                            controls 
                            className="w-full aspect-video object-contain"
                            playsInline
                        />
                    </div>
                )}

                <div className="space-y-5">
                    {visibleInputs.map(input => (
                        <div key={input.id} className="animate-in slide-in-from-left-2 duration-300">
                            <label className="block text-xs font-semibold text-gray-400 mb-1.5 uppercase tracking-wide">
                                {input.label}
                                <span className="text-gray-600 ml-1 font-mono font-normal text-[10px]">{`{{user.${input.variableName}}}`}</span>
                            </label>
                            
                            {input.type === 'select' ? (
                                <div className="relative group">
                                    <select 
                                        className="w-full bg-gray-900 border border-gray-700 rounded-lg p-2.5 text-sm text-white focus:border-purple-500 focus:ring-1 focus:ring-purple-500 outline-none appearance-none transition-all"
                                        value={userValues[input.variableName] || ''}
                                        onChange={(e) => handleInputChange(input.variableName, e.target.value)}
                                    >
                                        {input.options?.map(o => <option key={o} value={o}>{o}</option>)}
                                    </select>
                                    <ChevronDown className="absolute right-3 top-1/2 -translate-y-1/2 pointer-events-none text-gray-500 w-4 h-4" />
                                </div>
                            ) : input.type === 'image' ? (
                                <label className={`
                                    w-full min-h-[160px] border-2 border-dashed rounded-xl flex flex-col items-center justify-center 
                                    cursor-pointer transition-all relative overflow-hidden group
                                    ${userValues[input.variableName] ? 'border-purple-500/50 bg-gray-900' : 'border-gray-700 hover:border-gray-500 hover:bg-gray-800/30'}
                                `}>
                                    <input 
                                        type="file" 
                                        accept="image/*"
                                        className="hidden"
                                        onChange={(e) => handleImageUpload(input.variableName, e.target.files?.[0])}
                                    />
                                    
                                    {userValues[input.variableName] ? (
                                        <>
                                            <img 
                                                src={userValues[input.variableName]} 
                                                alt="Preview" 
                                                className="absolute inset-0 w-full h-full object-contain p-2 z-0" 
                                            />
                                            <div className="absolute inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity z-10">
                                                <div className="flex flex-col items-center text-white gap-2">
                                                    <Upload className="w-6 h-6" />
                                                    <span className="text-xs font-medium">点击更换图片</span>
                                                </div>
                                            </div>
                                        </>
                                    ) : (
                                        <>
                                            <div className="p-3 bg-gray-800 rounded-full mb-3 group-hover:scale-110 transition-transform">
                                                <Image className="w-6 h-6 text-gray-400" />
                                            </div>
                                            <span className="text-xs font-medium text-gray-300">点击上传图片</span>
                                            <span className="text-[10px] text-gray-500 mt-1">支持 JPG, PNG</span>
                                        </>
                                    )}
                                </label>
                            ) : input.type === 'boolean' ? (
                                <div className="flex items-center gap-3 p-3 bg-gray-900 border border-gray-800 rounded-lg">
                                     <button 
                                        onClick={() => handleInputChange(input.variableName, !userValues[input.variableName])}
                                        className={`w-11 h-6 rounded-full p-1 transition-colors duration-200 ease-in-out ${userValues[input.variableName] ? 'bg-purple-600' : 'bg-gray-700'}`}
                                     >
                                        <div className={`w-4 h-4 bg-white rounded-full shadow-md transform transition-transform duration-200 ${userValues[input.variableName] ? 'translate-x-5' : 'translate-x-0'}`} />
                                     </button>
                                     <span className="text-sm text-gray-300 font-medium">{userValues[input.variableName] ? '开启 (True)' : '关闭 (False)'}</span>
                                </div>
                            ) : (
                                <input 
                                    type={input.type === 'number' ? 'number' : 'text'}
                                    className="w-full bg-gray-900 border border-gray-700 rounded-lg p-2.5 text-sm text-white focus:border-purple-500 focus:ring-1 focus:ring-purple-500 outline-none transition-all placeholder:text-gray-600"
                                    value={userValues[input.variableName] || ''}
                                    onChange={(e) => handleInputChange(input.variableName, e.target.value)}
                                    placeholder={`输入 ${input.label}...`}
                                />
                            )}
                        </div>
                    ))}
                    {visibleInputs.length === 0 && (
                        <div className="text-center py-8 text-gray-500 text-xs border border-dashed border-gray-800 rounded-lg">
                            此工作流没有公开的用户输入参数
                        </div>
                    )}
                </div>
            </div>

            <div className="p-4 border-t border-gray-800 bg-gray-900/80 backdrop-blur">
                <button 
                    onClick={executeWorkflow}
                    disabled={isRunning}
                    className={`
                        w-full py-3 font-bold rounded-lg flex items-center justify-center gap-2 transition-all shadow-lg
                        ${isRunning 
                            ? 'bg-gray-700 text-gray-400 cursor-not-allowed' 
                            : 'bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-500 hover:to-indigo-500 text-white hover:shadow-purple-500/25 active:scale-[0.99]'}
                    `}
                >
                    {isRunning ? <Loader2 className="w-5 h-5 animate-spin" /> : <Play className="w-5 h-5 fill-current" />}
                    {isRunning ? '正在执行...' : '运行工作流 (Run)'}
                </button>
            </div>
        </div>

        {/* Right: Execution Console & Results */}
        <div className="w-full md:w-2/3 flex flex-col bg-[#0d1117] min-h-0">
            {/* Console Header */}
            <div className="h-14 min-h-[56px] px-4 border-b border-gray-800 flex justify-between items-center bg-gray-900 shadow-sm">
                <div className="flex items-center gap-3">
                    <div className="flex items-center gap-2 text-gray-300">
                        <Terminal className="w-4 h-4 text-green-400" />
                        <h3 className="font-mono text-sm font-semibold">Console Output</h3>
                    </div>
                    {isRunning && (
                        <span className="flex items-center gap-1.5 text-[10px] text-green-400 bg-green-900/20 px-2 py-0.5 rounded border border-green-900/50 animate-pulse">
                            <Wifi className="w-3 h-3" /> API Connected
                        </span>
                    )}
                </div>
                <button onClick={onClose} className="p-2 text-gray-500 hover:text-white hover:bg-gray-800 rounded-lg transition-colors">
                    <X className="w-5 h-5" />
                </button>
            </div>

            <div className="flex-1 flex flex-col min-h-0 relative">
                
                {/* Visual Results Gallery (Top of console) */}
                {results.length > 0 && (
                    <div className="border-b border-gray-800 bg-gray-900/50 p-4">
                         <div className="flex items-center gap-2 mb-3">
                            <h4 className="text-xs font-semibold text-gray-400 uppercase tracking-wider">执行结果</h4>
                            <span className="text-[10px] bg-gray-800 text-gray-500 px-1.5 rounded-full">{results.length}</span>
                         </div>
                         <div className="flex gap-4 overflow-x-auto pb-2 custom-scrollbar">
                             {results.map((res, i) => (
                                 <div key={i} className="flex-none w-64 h-80 bg-gray-950 border border-gray-800 rounded-lg p-3 flex flex-col gap-2 shadow-sm animate-in zoom-in-95 duration-300">
                                    <div className="flex items-center gap-2 pb-2 border-b border-gray-900">
                                        {res.type === 'image-gen' && <Image className="w-3.5 h-3.5 text-pink-500" />}
                                        {res.type === 'video-gen' && <Film className="w-3.5 h-3.5 text-orange-500" />}
                                        {res.type === 'llm' && <FileText className="w-3.5 h-3.5 text-blue-500" />}
                                        <span className="text-xs font-medium text-gray-300 truncate flex-1">{res.nodeTitle}</span>
                                    </div>
                                    
                                    <div className="flex-1 min-h-[120px] bg-gray-900 rounded border border-gray-800/50 flex items-center justify-center overflow-hidden relative group">
                                        {res.type === 'llm' ? (
                                            <div className="p-2 w-full h-full overflow-y-auto custom-scrollbar">
                                                <p className="text-[11px] text-gray-400 font-mono whitespace-pre-wrap leading-relaxed">{res.output}</p>
                                            </div>
                                        ) : (String(res.output).startsWith('http') || String(res.output).startsWith('data:')) ? (
                                            res.type === 'video-gen' ? (
                                                <div className="w-full h-full flex items-center justify-center bg-black relative group">
                                                    <video 
                                                        src={res.output} 
                                                        className="max-w-full max-h-full" 
                                                        controls 
                                                        playsInline
                                                    />
                                                    <a 
                                                        href={res.output} 
                                                        target="_blank" 
                                                        rel="noreferrer" 
                                                        className="absolute top-2 right-2 p-1.5 bg-gray-800/80 text-white rounded hover:bg-gray-700 transition-opacity opacity-0 group-hover:opacity-100"
                                                        title="下载/打开视频"
                                                    >
                                                        <Film className="w-4 h-4" />
                                                    </a>
                                                </div>
                                            ) : (
                                                <a href={res.output} target="_blank" rel="noreferrer" className="block w-full h-full relative">
                                                    <img src={res.output} alt="Output" className="w-full h-full object-cover transition-transform group-hover:scale-105" />
                                                    <div className="absolute bottom-1 right-1 bg-black/60 text-white text-[9px] px-1.5 rounded opacity-0 group-hover:opacity-100 transition-opacity">
                                                        打开
                                                    </div>
                                                </a>
                                            )
                                        ) : (
                                            <div className="text-center p-2">
                                                <AlertCircle className="w-6 h-6 text-yellow-500 mx-auto mb-1" />
                                                <p className="text-[10px] text-gray-500 break-all">{String(res.output).slice(0, 50)}...</p>
                                            </div>
                                        )}
                                    </div>
                                 </div>
                             ))}
                         </div>
                    </div>
                )}

                {/* Text Logs */}
                <div className="flex-1 overflow-y-auto p-4 font-mono text-xs space-y-1.5 custom-scrollbar bg-[#0d1117]">
                    {logs.length === 0 && !isRunning && (
                        <div className="h-full flex flex-col items-center justify-center text-gray-700">
                            <Terminal className="w-12 h-12 mb-4 opacity-20" />
                            <p>等待执行...</p>
                            <p className="text-[10px] mt-2 max-w-xs text-center opacity-60">请配置好左侧的用户输入参数，确保节点中包含有效的 API Key 和 Base URL。</p>
                        </div>
                    )}
                    {logs.map((logStr, i) => {
                        const { time, msg, type } = parseLog(logStr);
                        const colorClass = 
                            type === 'error' ? 'text-red-400 border-l-2 border-red-500 pl-2 bg-red-900/10' : 
                            type === 'success' ? 'text-green-400 border-l-2 border-green-500 pl-2' : 
                            type === 'warning' ? 'text-yellow-400' :
                            'text-gray-400';
                            
                        return (
                            <div key={i} className={`py-1 ${colorClass} break-all hover:bg-white/5 transition-colors rounded-r`}>
                                <span className="opacity-40 mr-3 text-[10px] select-none">{time}</span>
                                <span>{msg}</span>
                            </div>
                        );
                    })}
                    <div ref={logEndRef} />
                </div>
            </div>
        </div>
      </div>
    </div>
  );
};

export default PreviewModal;