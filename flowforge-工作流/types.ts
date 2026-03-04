
// Define the types of inputs a creator can expose to the end user
export type UserInputType = 'text' | 'number' | 'select' | 'image' | 'boolean';

// Definition of a user input field (The "Frontend" part)
export interface GlobalInput {
  id: string;
  label: string;
  type: UserInputType;
  options?: string[]; // For 'select' type
  defaultValue?: any;
  description?: string;
  variableName: string; // The {{variable}} name used in mapping
  isExposed?: boolean; // NEW: If false, it's an internal variable (hidden from end-user)
  
  // 用于智能删除由"设为用户输入"按钮自动创建的输入
  _createdByPromote?: boolean; // 标记是否由"设为用户输入"按钮创建
  _linkedToNodeId?: string; // 关联的节点ID
  _linkedToParamKey?: string; // 关联的参数key
}

// Supported AI Model Types
export type NodeType = 'llm' | 'image-gen' | 'video-gen' | 'utility';

// Definition of a Backend Node (The "Backend" part)
export interface WorkflowNode {
  id: string;
  type: NodeType;
  title: string;
  modelId: string; // e.g., 'gemini-1.5-pro', 'sdxl', 'veo'
  
  // The internal configuration of the model. 
  // Values can be static literals OR reference strings like "{{user.resolution}}"
  parameters: Record<string, any>; 
}

// The entire document structure
export interface Workflow {
  id: string;
  name: string;
  description: string;
  previewVideoUrl?: string; // NEW: URL/Base64 of the reference video for this template
  inputs: GlobalInput[];
  nodes: WorkflowNode[];
}

// Helper for model definitions (Meta-data for the UI)
export interface ModelDefinition {
  id: string;
  name: string;
  type: NodeType;
  capabilities: string[];
  // Parameters this model accepts
  params: ModelParameterDef[];
}

export interface ModelParameterDef {
  key: string;
  label: string;
  // Added 'image-array' for multi-ref input, 'slider' for numeric ranges
  type: 'string' | 'number' | 'select' | 'boolean' | 'image' | 'image-array' | 'slider'; 
  options?: string[]; // For select
  min?: number; // For slider
  max?: number; // For slider
  step?: number; // For slider
  default?: any;
  required?: boolean;
  description?: string; // Tooltip helper
}
