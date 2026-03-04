"""
FlowForge 工作流执行器

负责解析和执行 FlowForge 定义的工作流
"""

import re
import json
from typing import Dict, Any, List, Optional
import httpx
from backend.config import settings


class WorkflowExecutor:
    """工作流执行器"""

    def __init__(self):
        self.context: Dict[str, Any] = {}
        self.node_outputs: Dict[str, Any] = {}

    def set_user_inputs(self, user_inputs: Dict[str, Any]):
        """设置用户输入变量"""
        self.context["user"] = user_inputs

    def resolve_variable(self, value: Any) -> Any:
        """
        解析变量引用
        支持格式：
        - {{user.variableName}} - 用户输入
        - {{node-xxx.output}} - 节点输出
        """
        if not isinstance(value, str):
            return value

        # 查找所有变量引用
        pattern = r"\{\{([^}]+)\}\}"
        matches = re.findall(pattern, value)

        if not matches:
            return value

        # 如果整个字符串就是一个变量引用，直接返回值
        if len(matches) == 1 and value == f"{{{{{matches[0]}}}}}":
            path = matches[0].strip()
            return self._get_value_by_path(path)

        # 否则进行字符串替换
        result = value
        for match in matches:
            path = match.strip()
            replacement = str(self._get_value_by_path(path))
            result = result.replace(f"{{{{{match}}}}}", replacement)

        return result

    def _get_value_by_path(self, path: str) -> Any:
        """通过路径获取值，如 user.name 或 node-123.output"""
        parts = path.split(".", 1)
        if len(parts) != 2:
            raise ValueError(f"Invalid variable path: {path}")

        namespace, key = parts

        if namespace == "user":
            return self.context.get("user", {}).get(key)
        elif namespace.startswith("node-"):
            return self.node_outputs.get(namespace, {}).get(key)
        else:
            raise ValueError(f"Unknown namespace: {namespace}")

    async def execute_node(self, node: Dict[str, Any]) -> Any:
        """执行单个节点"""
        node_id = node["id"]
        node_type = node["type"]
        model_id = node["modelId"]
        parameters = node.get("parameters", {})

        # 解析所有参数中的变量
        resolved_params = {}
        for key, value in parameters.items():
            resolved_params[key] = self.resolve_variable(value)

        print(f"[WorkflowExecutor] 执行节点 {node_id} ({node_type}) - 模型: {model_id}")
        print(
            f"[WorkflowExecutor] 解析后参数: {json.dumps(resolved_params, ensure_ascii=False, indent=2)}"
        )

        # 根据节点类型执行
        if node_type == "llm":
            result = await self._execute_llm(model_id, resolved_params)
        elif node_type == "image-gen":
            result = await self._execute_image_gen(model_id, resolved_params)
        elif node_type == "video-gen":
            result = await self._execute_video_gen(model_id, resolved_params)
        elif node_type == "utility":
            result = await self._execute_utility(model_id, resolved_params)
        else:
            raise ValueError(f"Unknown node type: {node_type}")

        # 保存节点输出
        self.node_outputs[node_id] = result

        return result

    async def _execute_llm(
        self, model_id: str, params: Dict[str, Any]
    ) -> Dict[str, Any]:
        """执行 LLM 节点"""
        from backend.services.llm_api import generate_text_async

        system_prompt = params.get("systemPrompt", "")
        user_prompt = params.get("userPrompt", "")

        # 如果有参考图，添加到 user_prompt
        reference_images = params.get("referenceImages", [])
        if reference_images:
            user_prompt = f"{user_prompt}\n\n[参考图片: {', '.join(reference_images)}]"

        text = await generate_text_async(
            prompt=user_prompt, system_prompt=system_prompt, model=model_id
        )

        return {"output": text, "type": "text"}

    async def _execute_image_gen(
        self, model_id: str, params: Dict[str, Any]
    ) -> Dict[str, Any]:
        """执行图像生成节点"""
        import asyncio
        from backend.services.image_api import ImageAPIService

        # 获取参数并进行类型转换
        prompt = params.get("prompt", "")
        aspect_ratio = params.get("aspect_ratio", "9:16")
        image_size = params.get("image_size", "2K")

        # number_of_images - 不作为API参数,而是并行发送多次请求
        number_of_images = params.get("number_of_images", 1)
        if isinstance(number_of_images, str):
            try:
                number_of_images = int(number_of_images)
            except ValueError:
                number_of_images = 1

        reference_images = params.get("reference_images", [])
        api_key = params.get("api_key")
        base_url = params.get("base_url")

        # 其他可选参数
        safety_filter_level = params.get(
            "safety_filter_level", "block_medium_and_above"
        )
        person_generation = params.get("person_generation", "allow_adult")

        print(f"[WorkflowExecutor] 图像生成参数:")
        print(f"  - prompt: {prompt[:100]}...")
        print(f"  - aspect_ratio: {aspect_ratio}")
        print(f"  - image_size: {image_size}")
        print(
            f"  - number_of_images: {number_of_images} (将并行发送 {number_of_images} 次请求)"
        )
        print(f"  - reference_images: {reference_images}")
        print(f"  - safety_filter_level: {safety_filter_level}")
        print(f"  - person_generation: {person_generation}")

        # 创建 API 服务实例
        image_service = ImageAPIService()
        if base_url:
            image_service.base_url = base_url.rstrip("/")
        if api_key:
            image_service.api_key = api_key

        # 处理参考图片 - 支持多张
        reference_image_paths = []
        if reference_images and len(reference_images) > 0:
            reference_image_paths = reference_images
            print(f"[WorkflowExecutor] 使用 {len(reference_image_paths)} 张参考图片")

        # 并行发送多次请求 (每次请求只生成1张图)
        async def generate_single_image(index: int):
            try:
                # 如果有多张参考图,循环使用
                ref_img = (
                    reference_image_paths[index % len(reference_image_paths)]
                    if reference_image_paths
                    else None
                )

                print(
                    f"[WorkflowExecutor] 发送第 {index + 1}/{number_of_images} 次图像生成请求..."
                )

                result = await image_service.generate_image(
                    prompt=prompt,
                    reference_image_path=ref_img,
                    aspect_ratio=aspect_ratio,
                    image_size=image_size,
                    model=model_id,
                    # 不传 number_of_images 参数,让API返回单张图片
                )

                if result.get("data") and len(result["data"]) > 0:
                    return result["data"][0].get("url", "")
                return None

            except Exception as e:
                print(f"[WorkflowExecutor] 第 {index + 1} 次请求失败: {e}")
                return None

        # 并行发送所有请求
        tasks = [generate_single_image(i) for i in range(number_of_images)]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # 过滤出成功的结果
        image_urls = [url for url in results if url and isinstance(url, str)]

        if not image_urls:
            raise ValueError(f"图像生成失败: {number_of_images} 次请求全部失败")

        print(
            f"[WorkflowExecutor] 图像生成完成: 成功 {len(image_urls)}/{number_of_images} 张"
        )
        for i, url in enumerate(image_urls, 1):
            print(f"  [{i}] {url}")

        # 返回第一张图片的 URL (主要输出)
        return {
            "output": image_urls[0],
            "type": "image",
            "url": image_urls[0],
            "all_urls": image_urls,  # 所有生成的图片URL
        }

    async def _execute_video_gen(
        self, model_id: str, params: Dict[str, Any]
    ) -> Dict[str, Any]:
        """执行视频生成节点 - 使用统一模型注册系统"""
        from backend.services.model_registry import get_registry
        import asyncio
        from pathlib import Path
        from datetime import datetime

        # 获取模型注册中心
        registry = get_registry()

        # 准备覆盖参数
        override_params = {}
        if params.get("api_key"):
            override_params["api_key"] = params["api_key"]
        if params.get("base_url"):
            override_params["base_url"] = params["base_url"]
        if params.get("api_path"):
            override_params["api_path"] = params["api_path"]

        # model_id 是节点的 modelId（如 "t8veo"），params.get('model') 是用户选择的实际模型（如 "veo3.1-pro"）
        # 使用 model_id 获取服务，model 参数会通过 param_mapping 传递
        actual_model_id = model_id
        user_selected_model = params.get("model", "")

        print(f"[WorkflowExecutor] 视频生成模型ID: {actual_model_id}")
        print(f"[WorkflowExecutor] 用户选择的模型: {user_selected_model}")
        print(f"[WorkflowExecutor] 完整参数: {params}")

        # 获取服务实例
        service = registry.get_service(
            actual_model_id, override_params if override_params else None
        )

        if not service:
            # 如果模型未注册，回退到旧的逻辑（向后兼容）
            print(f"[WorkflowExecutor] 模型 {actual_model_id} 未注册，使用传统视频API")
            from backend.services.video_api import generate_video_async

            prompt = params.get("prompt", "")
            image_url = params.get("imageUrl")
            end_image_url = params.get("endImageUrl")
            duration = params.get("duration", 5)
            aspect_ratio = params.get("aspectRatio", "9:16")

            video_url = await generate_video_async(
                prompt=prompt,
                image_url=image_url,
                end_image_url=end_image_url,
                model=model_id,
                duration=duration,
                aspect_ratio=aspect_ratio,
            )

            return {"output": video_url, "type": "video", "url": video_url}

        print(f"[WorkflowExecutor] 使用统一API服务: {actual_model_id}")
        print(f"[WorkflowExecutor] 用户选择模型: {user_selected_model}")
        print(f"[WorkflowExecutor] 完整参数: {json.dumps(params, ensure_ascii=False)}")

        # 创建视频生成任务
        result = await service.generate(params)

        print(f"[WorkflowExecutor] API响应: {json.dumps(result, ensure_ascii=False)}")

        if not result["success"]:
            raise ValueError(f"视频生成失败: {result['error']}")

        generation_id = result["generation_id"]
        print(f"[WorkflowExecutor] 视频任务已创建: {generation_id}")

        # 轮询查询任务状态
        max_wait_time = 600  # 最多等待10分钟
        poll_interval = 10  # 每10秒查询一次
        elapsed_time = 0

        while elapsed_time < max_wait_time:
            status_result = await service.check_status(generation_id)

            if status_result["status"] == "completed":
                video_url = status_result["result_url"]
                if not video_url:
                    raise ValueError("视频生成完成但未返回URL")

                print(f"[WorkflowExecutor] 视频生成完成: {video_url}")

                # 下载视频到本地
                output_dir = Path(settings.OUTPUTS_DIR) / "videos"
                output_dir.mkdir(parents=True, exist_ok=True)

                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                save_path = (
                    output_dir
                    / f"{actual_model_id}_{timestamp}_{generation_id[:8]}.mp4"
                )

                # 尝试下载
                success = await service.download(generation_id, str(save_path))

                if success:
                    # 返回本地路径
                    return {
                        "output": str(save_path),
                        "type": "video",
                        "url": video_url,
                        "local_path": str(save_path),
                    }
                else:
                    # 下载失败，返回在线URL
                    return {"output": video_url, "type": "video", "url": video_url}

            elif status_result["status"] == "failed":
                raise ValueError(f"视频生成失败: {status_result['error']}")

            # 继续等待
            print(
                f"[WorkflowExecutor] 视频生成中... 状态: {status_result['status']}, 进度: {status_result['progress']}%"
            )
            await asyncio.sleep(poll_interval)
            elapsed_time += poll_interval

        raise ValueError(f"视频生成超时（超过{max_wait_time}秒）")

    async def _execute_utility(
        self, model_id: str, params: Dict[str, Any]
    ) -> Dict[str, Any]:
        """执行工具节点"""
        # 工具节点可以是变量转换、条件判断等
        # 目前简单返回输入
        return {"output": params.get("input", ""), "type": "utility"}

    async def execute_workflow(
        self, workflow: Dict[str, Any], user_inputs: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        执行完整工作流

        Args:
            workflow: FlowForge 工作流定义
            user_inputs: 用户输入数据，键为 variableName

        Returns:
            包含所有节点输出的字典
        """
        # 设置用户输入
        self.set_user_inputs(user_inputs)

        nodes = workflow.get("nodes", [])

        if not nodes:
            raise ValueError("工作流中没有节点")

        # 顺序执行所有节点
        for node in nodes:
            await self.execute_node(node)

        # 返回所有节点输出和最后一个节点的结果
        last_node_id = nodes[-1]["id"]
        final_output = self.node_outputs.get(last_node_id, {})

        return {
            "final_output": final_output,
            "all_outputs": self.node_outputs,
            "context": self.context,
        }


def extract_workflow_inputs(workflow: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    从工作流中提取需要用户输入的字段

    Returns:
        [
            {
                'id': 'input-1',
                'variableName': 'product_name',
                'label': '产品名称',
                'type': 'text',
                'required': True
            },
            ...
        ]
    """
    inputs = workflow.get("inputs", [])

    # 过滤掉 isExposed = False 的内部变量
    exposed_inputs = [inp for inp in inputs if inp.get("isExposed", True)]

    return exposed_inputs
