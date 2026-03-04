/**
 * 工作流执行器 - 直接在前端执行工作流（复制自 FlowForge PreviewModal）
 */
import { ref } from 'vue';

export interface WorkflowNode {
  id: string;
  title: string;
  type: string;
  modelId: string;
  parameters: Record<string, any>;
}

export interface Workflow {
  id: string;
  name: string;
  description?: string;
  nodes: WorkflowNode[];
  inputs?: any[];
  previewVideoUrl?: string;
}

export interface ExecutionLog {
  time: string;
  msg: string;
  type: 'info' | 'error' | 'success' | 'warning';
}

export interface ExecutionResult {
  nodeTitle: string;
  type: string;
  output: any;
}

const sleep = (ms: number) => new Promise(resolve => setTimeout(resolve, ms));

export function useWorkflowExecutor() {
  const isRunning = ref(false);
  const logs = ref<ExecutionLog[]>([]);
  const results = ref<ExecutionResult[]>([]);

  const addLog = (msg: string, type: ExecutionLog['type'] = 'info') => {
    const time = new Date().toLocaleTimeString();
    logs.value.push({ time, msg, type });
  };

  const resolveParam = (value: any, context: any): any => {
    if (typeof value !== 'string') return value;
    
    // Simple variable replacement {{user.name}} 或 {{node.xxx.output}}
    const result = value.replace(/\{\{(.*?)\}\}/g, (match, path) => {
      const parts = path.trim().split('.');
      let current = context;
      
      console.log(`[WorkflowExecutor] 解析变量: ${path}`);
      console.log(`[WorkflowExecutor] - 路径部分:`, parts);
      
      for (const part of parts) {
        console.log(`[WorkflowExecutor] - 访问: ${part}, 当前值:`, current);
        current = current?.[part];
      }
      
      if (current !== undefined) {
        console.log(`[WorkflowExecutor] ✓ 解析成功: ${path} =`, 
          typeof current === 'string' && current.length > 100 
            ? current.substring(0, 100) + '...' 
            : current
        );
        return current;
      } else {
        console.warn(`[WorkflowExecutor] ⚠️ 未找到变量: ${path}，保持原样`);
        console.log(`[WorkflowExecutor] - 当前 context.node:`, Object.keys(context.node || {}));
        console.log(`[WorkflowExecutor] - 当前 context.user:`, Object.keys(context.user || {}));
        return match; // 返回原始的 {{...}}
      }
    });
    
    return result;
  };

  const executeNode = async (node: WorkflowNode, context: any) => {
    addLog(`正在准备节点: ${node.title} (${node.modelId})...`, 'info');
    
    console.log(`[WorkflowExecutor] ===== 执行节点 =====`);
    console.log(`[WorkflowExecutor] 节点标题: ${node.title}`);
    console.log(`[WorkflowExecutor] 节点类型: ${node.type}`);
    console.log(`[WorkflowExecutor] 模型ID: ${node.modelId}`);
    console.log(`[WorkflowExecutor] 原始参数:`, JSON.stringify(node.parameters, null, 2));

    // 1. Resolve Parameters (使用工作流内置参数，然后用用户输入覆盖)
    const resolvedParams: Record<string, any> = {};
    for (const [key, val] of Object.entries(node.parameters)) {
      if (Array.isArray(val)) {
        resolvedParams[key] = val.map(item => resolveParam(item, context));
      } else {
        resolvedParams[key] = resolveParam(val, context);
      }
    }
    
    console.log(`[WorkflowExecutor] 解析后的参数:`, JSON.stringify(resolvedParams, null, 2));

    // 2. Extract Config (优先使用节点内置的配置，这样隐藏的 API Key 也能工作)
    const apiKey = resolvedParams['api_key'] || context.user['api_key'] || '';
    const baseUrl = (resolvedParams['base_url'] || context.user['base_url'] || 'https://api.openai.com').replace(/\/+$/, '');

    console.log(`[WorkflowExecutor] ===== API 配置 =====`);
    console.log(`[WorkflowExecutor] Base URL: ${baseUrl}`);
    console.log(`[WorkflowExecutor] API Key: ${apiKey ? '***' + apiKey.slice(-4) : '(空)'}`);
    console.log(`[WorkflowExecutor] API Key 长度: ${apiKey ? apiKey.length : 0}`);
    console.log(`[WorkflowExecutor] API Key 来源: ${resolvedParams['api_key'] ? '节点参数' : (context.user['api_key'] ? '用户输入' : '无')}`);

    if (!apiKey) {
      throw new Error(`缺少 API Key。请在节点参数或工作流配置中添加 'api_key'。`);
    }
    
    // 检查是否是占位符（没有被正确解析）
    if (apiKey.includes('{{') || apiKey.includes('}}')) {
      console.error(`[WorkflowExecutor] ❌ API Key 包含占位符，可能未正确解析: ${apiKey}`);
      throw new Error(`API Key 未正确解析，仍包含占位符: ${apiKey}`);
    }

    // Clean params
    const apiParams = { ...resolvedParams };
    delete apiParams['api_key'];
    delete apiParams['base_url'];
    delete apiParams['system_instruction'];
    delete apiParams['prompt'];
    delete apiParams['image_urls'];

    if (node.modelId === 'gemini-3-pro-image-preview') {
      delete apiParams['reference_images'];
      delete apiParams['mask_image'];
      delete apiParams['image_size'];
      delete apiParams['aspect_ratio'];
      delete apiParams['person_generation'];
      delete apiParams['number_of_images'];
      delete apiParams['safety_filter_level'];
    }

    // 3. Construct Request
    let url = '';
    let body: any = {};
    const headers: Record<string, string> = {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${apiKey}`
    };

    if (node.modelId === 'gemini-3-pro-image-preview') {
      url = `${baseUrl}/v1beta/models/${node.modelId}:generateContent`;
      const parts: any[] = [{ text: resolvedParams['prompt'] }];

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
      url = `${baseUrl}/v1/video/create`;
      const images: string[] = [];

      const startImg = resolvedParams['image_url'] || resolvedParams['imageInput'];
      if (startImg && typeof startImg === 'string' && startImg.length > 0) {
        images.push(startImg);
        addLog('已添加首帧参考图', 'info');
      }

      const endImg = resolvedParams['last_frame_image'];
      if (endImg && typeof endImg === 'string' && endImg.length > 0) {
        images.push(endImg);
        addLog('已添加尾帧参考图', 'info');
      }

      body = {
        model: 'veo_3_1-fast',
        prompt: resolvedParams['prompt'],
        images: images,
        enhance_prompt: true,
        enable_upsample: true,
        aspect_ratio: resolvedParams['aspect_ratio'] || '16:9'
      };
    } else if (node.type === 'llm') {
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
      url = `${baseUrl}/v1/video/generations`;
      body = {
        model: node.modelId,
        prompt: resolvedParams['prompt'],
        ...apiParams
      };
    }

    addLog(`API 请求地址: ${url}`, 'info');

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
    addLog(`API 响应成功`, 'success');

    // 5. Parse Output
    let outputContent: any = null;

    if (node.modelId === 'gemini-3-pro-image-preview') {
      const part = data.candidates?.[0]?.content?.parts?.[0];
      if (part?.inlineData) {
        outputContent = `data:${part.inlineData.mimeType};base64,${part.inlineData.data}`;
      } else if (part?.text) {
        outputContent = part.text;
      }
    } else if (node.modelId === 'veo_3_1-fast') {
      if (data.id) {
        addLog(`任务已提交 (ID: ${data.id})，开始轮询结果...`, 'info');
        const taskId = data.id;
        let attempts = 0;
        const maxAttempts = 120;

        while (attempts < maxAttempts) {
          await sleep(5000);
          attempts++;

          try {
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
              const status = (pollData.status || pollData.state || '').toUpperCase();

              if (attempts % 4 === 0) {
                addLog(`任务处理中... [${status}] (${attempts * 5}s)`, 'info');
              }

              if (status === 'COMPLETED' || status === 'SUCCEEDED' || status === 'SUCCESS') {
                outputContent = pollData.video_url || pollData.url || pollData.output;

                if (!outputContent && pollData.output?.video) {
                  outputContent = pollData.output.video;
                }

                addLog(`任务完成! URL: ${outputContent}`, 'success');
                break;
              } else if (status === 'FAILED' || status === 'FAIL') {
                throw new Error(`视频生成任务失败: ${JSON.stringify(pollData)}`);
              }
            }
          } catch (err: any) {
            console.warn('Poll error:', err);
          }
        }

        if (!outputContent) {
          throw new Error(`视频生成超时 (${maxAttempts * 5}秒)`);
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
      // 优先使用 URL
      outputContent = data.data?.[0]?.url;
      
      // 如果没有 URL，检查 b64_json
      if (!outputContent && data.data?.[0]?.b64_json) {
        const b64 = data.data[0].b64_json;
        // 如果是纯 base64 数据（不带 data: 前缀），添加前缀
        if (!b64.startsWith('data:')) {
          outputContent = `data:image/png;base64,${b64}`;
          console.log('[WorkflowExecutor] 将纯 base64 数据转换为 data URI');
        } else {
          outputContent = b64;
        }
      }
      
      // 检查 output 数组
      if (!outputContent && Array.isArray(data.output)) {
        outputContent = data.output[0];
        // 同样检查是否需要添加前缀
        if (outputContent && typeof outputContent === 'string' && !outputContent.startsWith('data:') && !outputContent.startsWith('http')) {
          outputContent = `data:image/png;base64,${outputContent}`;
          console.log('[WorkflowExecutor] 将 output 数组中的纯 base64 数据转换为 data URI');
        }
      }
    } else if (node.type === 'video-gen') {
      outputContent = data.data?.[0]?.url || data.output || data.id;
    }

    if (!outputContent) {
      outputContent = JSON.stringify(data);
      addLog('无法解析标准输出字段，使用原始 JSON 作为输出。', 'warning');
    }

    return outputContent;
  };

  const executeWorkflow = async (workflow: Workflow, userValues: Record<string, any>) => {
    if (isRunning.value) return;

    isRunning.value = true;
    logs.value = [];
    results.value = [];

    addLog(`=== 开始工作流: ${workflow.name} ===`, 'info');

    // 构建完整的 context，包含所有用户输入（包括隐藏的）
    const context: Record<string, any> = {
      user: { ...userValues },
      node: {}
    };
    
    // 添加工作流中定义的所有输入的默认值（包括隐藏的输入，如 API Key）
    if (workflow.inputs && Array.isArray(workflow.inputs)) {
      console.log('[WorkflowExecutor] 处理工作流输入定义...');
      workflow.inputs.forEach((input: any) => {
        const varName = input.variableName;
        
        // 如果用户没有提供值，且有默认值，则使用默认值
        if (context.user[varName] === undefined && input.defaultValue !== undefined) {
          context.user[varName] = input.defaultValue;
          console.log(`[WorkflowExecutor] 使用默认值: ${varName} = ${
            input.type === 'text' && varName.toLowerCase().includes('key') 
              ? '***' + String(input.defaultValue).slice(-4) 
              : input.defaultValue
          }`);
        }
        
        // 如果是隐藏的输入（isExposed: false），确保使用默认值
        if (input.isExposed === false && input.defaultValue !== undefined) {
          context.user[varName] = input.defaultValue;
          console.log(`[WorkflowExecutor] 隐藏输入: ${varName} = ${
            input.type === 'text' && varName.toLowerCase().includes('key')
              ? '***' + String(input.defaultValue).slice(-4)
              : input.defaultValue
          }`);
        }
      });
    }
    
    console.log('[WorkflowExecutor] Context 准备完成，user 变量数:', Object.keys(context.user).length);

    try {
      // 智能并行执行：分析节点依赖关系，无依赖的节点可以并行执行
      console.log('[WorkflowExecutor] ========== 分析节点依赖关系 ==========');
      
      const executed = new Set<string>(); // 已执行的节点
      const executing = new Map<string, Promise<any>>(); // 正在执行的节点
      
      // 检查节点是否依赖其他节点
      const getDependencies = (node: WorkflowNode): string[] => {
        const deps: string[] = [];
        const params = JSON.stringify(node.parameters);
        
        // 查找所有 {{node.xxx.output}} 引用
        const matches = params.matchAll(/\{\{node\.([^.}]+)\.output\}\}/g);
        for (const match of matches) {
          const nodeId = match[1];
          if (nodeId && !deps.includes(nodeId)) {
            deps.push(nodeId);
          }
        }
        
        return deps;
      };
      
      // 执行单个节点（带依赖检查）
      const executeNodeWithDeps = async (node: WorkflowNode): Promise<void> => {
        // 🔒 关键修复：如果已经执行过，直接返回
        if (executed.has(node.id)) {
          console.log(`[WorkflowExecutor] ⏭️  节点 [${node.title}] 已执行，跳过`);
          return;
        }
        
        // 🔒 关键修复：如果正在执行，等待执行完成（避免重复执行）
        if (executing.has(node.id)) {
          console.log(`[WorkflowExecutor] ⏳ 节点 [${node.title}] 正在执行，等待...`);
          await executing.get(node.id);
          return;
        }
        
        // 获取依赖
        const deps = getDependencies(node);
        console.log(`[WorkflowExecutor] 📋 节点 [${node.title}] (${node.id}) 依赖:`, deps.length > 0 ? deps : '无依赖');
        
        // 等待所有依赖节点完成
        if (deps.length > 0) {
          console.log(`[WorkflowExecutor] ⏳ 节点 [${node.title}] 等待依赖节点完成...`);
          const depNodes = workflow.nodes.filter(n => deps.includes(n.id));
          await Promise.all(depNodes.map(executeNodeWithDeps));
        }
        
        // 🔒 关键修复：在创建 Promise 前再次检查（双重检查锁）
        if (executed.has(node.id)) {
          console.log(`[WorkflowExecutor] ⏭️  节点 [${node.title}] 依赖等待期间已被执行，跳过`);
          return;
        }
        
        if (executing.has(node.id)) {
          console.log(`[WorkflowExecutor] ⏳ 节点 [${node.title}] 依赖等待期间已开始执行，等待...`);
          await executing.get(node.id);
          return;
        }
        
        // 创建执行 Promise
        const executePromise = (async () => {
          try {
            console.log(`[WorkflowExecutor] ▶️  ========== 开始执行: ${node.title} (${node.id}) ==========`);
            
            const output = await executeNode(node, context);
            
            // 存储节点输出到 context
            context.node[node.id] = { output };
            
            console.log(`[WorkflowExecutor] ✅ 节点 [${node.title}] 输出已存储到 context.node['${node.id}']`);
            console.log(`[WorkflowExecutor] - 输出类型: ${typeof output}`);
            console.log(`[WorkflowExecutor] - 输出内容:`, 
              typeof output === 'string' && output.length > 100 
                ? output.substring(0, 100) + '...' 
                : output
            );
            console.log(`[WorkflowExecutor] - 当前所有节点输出:`, Object.keys(context.node));
            
            results.value.push({
              nodeTitle: node.title,
              type: node.type,
              output: output
            });
            
            // 🔒 关键修复：标记为已执行（放在 finally 之前）
            executed.add(node.id);
            console.log(`[WorkflowExecutor] ✓ 节点 [${node.title}] 标记为已执行 (${executed.size}/${workflow.nodes.length})`);
          } catch (nodeError: any) {
            addLog(`节点 [${node.title}] 执行出错: ${nodeError.message}`, 'error');
            // 即使出错也标记为已执行，避免重试
            executed.add(node.id);
            throw nodeError;
          } finally {
            executing.delete(node.id);
          }
        })();
        
        // 🔒 关键修复：立即注册到 executing（在 await 之前）
        executing.set(node.id, executePromise);
        await executePromise;
      };
      
      // 并行执行所有节点（会自动处理依赖）
      console.log(`[WorkflowExecutor] ========================================`);
      console.log(`[WorkflowExecutor] 🚀 开始并行执行 ${workflow.nodes.length} 个节点...`);
      console.log(`[WorkflowExecutor] 节点列表:`);
      workflow.nodes.forEach((node, idx) => {
        console.log(`[WorkflowExecutor]   ${idx + 1}. ${node.title} (${node.id}) - 类型: ${node.type}`);
      });
      console.log(`[WorkflowExecutor] ========================================`);
      
      await Promise.all(workflow.nodes.map(executeNodeWithDeps));
      
      console.log('[WorkflowExecutor] ========================================');
      console.log(`[WorkflowExecutor] ✅ 所有节点执行完成`);
      console.log(`[WorkflowExecutor] - 预期节点数: ${workflow.nodes.length}`);
      console.log(`[WorkflowExecutor] - 实际执行数: ${executed.size}`);
      console.log(`[WorkflowExecutor] - 结果数量: ${results.value.length}`);
      console.log(`[WorkflowExecutor] ========================================`);
      addLog(`=== 工作流执行完成 (${executed.size}/${workflow.nodes.length} 个节点) ===`, 'success');
    } catch (e: any) {
      addLog(`工作流异常终止。`, 'error');
      throw e;
    } finally {
      isRunning.value = false;
    }

    return results.value;
  };

  return {
    isRunning,
    logs,
    results,
    executeWorkflow
  };
}
