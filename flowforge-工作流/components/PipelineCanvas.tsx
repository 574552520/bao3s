import React from 'react';
import { WorkflowNode, NodeType } from '../types';
import { ArrowDown, Wand2, Image as ImageIcon, Video, Bot, X, ArrowRight } from 'lucide-react';

interface Props {
  nodes: WorkflowNode[];
  selectedId: string | null;
  onSelect: (id: string) => void;
  onRemove: (id: string) => void;
}

const PipelineCanvas: React.FC<Props> = ({ nodes, selectedId, onSelect, onRemove }) => {
  
  const getNodeColor = (type: NodeType) => {
    switch (type) {
      case 'llm': return 'from-blue-900/30 to-indigo-900/30 border-blue-500/30 hover:border-blue-500/50';
      case 'image-gen': return 'from-pink-900/30 to-rose-900/30 border-pink-500/30 hover:border-pink-500/50';
      case 'video-gen': return 'from-orange-900/30 to-amber-900/30 border-orange-500/30 hover:border-orange-500/50';
      default: return 'from-gray-800/40 to-gray-700/40 border-gray-600';
    }
  };

  const getStepLabel = (type: NodeType) => {
      switch(type) {
          case 'llm': return '文本处理 (Text)';
          case 'image-gen': return '图像生成 (Image)';
          case 'video-gen': return '视频生成 (Video)';
          default: return '处理';
      }
  }

  const getNodeIcon = (type: NodeType) => {
    switch (type) {
        case 'llm': return <Bot className="w-5 h-5 text-blue-400" />;
        case 'image-gen': return <ImageIcon className="w-5 h-5 text-pink-400" />;
        case 'video-gen': return <Video className="w-5 h-5 text-orange-400" />;
        default: return <Wand2 className="w-5 h-5 text-gray-400" />;
      }
  };

  return (
    <div className="max-w-xl mx-auto space-y-0 pb-20 pt-4">
      {nodes.map((node, index) => {
        const isSelected = selectedId === node.id;
        const colorClasses = getNodeColor(node.type);

        return (
          <div key={node.id} className="relative pl-14 pb-10 last:pb-0">
             
             {/* Timeline Line (Gradient) */}
             {index < nodes.length - 1 && (
                 <div className="absolute left-[23px] top-10 bottom-0 w-0.5 bg-gradient-to-b from-gray-700 via-gray-600 to-gray-800"></div>
             )}

             {/* Step Number Badge */}
             <div className={`absolute left-2 top-0 w-9 h-9 rounded-xl flex items-center justify-center font-bold text-sm z-10 shadow-lg transition-all duration-300
                ${isSelected 
                    ? 'bg-white text-black scale-110 ring-4 ring-purple-500/30' 
                    : 'bg-gray-800 text-gray-500 border border-gray-700 group-hover:border-gray-500'}
             `}>
                {index + 1}
             </div>

            {/* The Node Card */}
            <div 
              onClick={() => onSelect(node.id)}
              className={`
                relative group rounded-xl border p-5 cursor-pointer transition-all duration-300 backdrop-blur-md
                bg-gradient-to-br ${colorClasses}
                ${isSelected ? 'shadow-[0_0_30px_rgba(0,0,0,0.5)] ring-1 ring-white/20 translate-x-2' : 'hover:translate-x-1 shadow-lg'}
              `}
            >
               {/* Delete Button */}
               <button 
                 onClick={(e) => { e.stopPropagation(); onRemove(node.id); }}
                 className="absolute top-2 right-2 p-1.5 rounded-lg bg-black/20 text-gray-500 hover:text-red-400 hover:bg-red-900/30 transition-all opacity-0 group-hover:opacity-100"
                 title="删除节点"
               >
                 <X className="w-3.5 h-3.5" />
               </button>

               <div className="flex items-start gap-4">
                  <div className={`p-3 rounded-lg bg-black/30 border border-white/5 ${isSelected ? 'shadow-inner' : ''}`}>
                    {getNodeIcon(node.type)}
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 mb-1.5">
                        <span className="text-[10px] font-bold text-gray-400 uppercase tracking-wider">{getStepLabel(node.type)}</span>
                        {/* <span className="w-1 h-1 rounded-full bg-gray-600"></span> */}
                    </div>
                    <h3 className="text-lg font-semibold text-white tracking-tight truncate pr-6 mb-1">{node.title}</h3>
                    <div className="flex items-center gap-2 text-xs text-gray-500">
                        <span className="bg-black/30 px-1.5 py-0.5 rounded text-[10px] font-mono border border-gray-800">{node.modelId}</span>
                        <span className="font-mono opacity-50">ID: {node.id.slice(-4)}</span>
                    </div>
                    
                    {/* Visualizing Mapped Params */}
                    <div className="mt-4 flex flex-wrap gap-2">
                        {Object.entries(node.parameters).slice(0, 3).map(([key, val]) => {
                            const valStr = String(val);
                            const isVar = valStr.includes('{{');
                            if (!valStr) return null; // skip empty

                            return (
                                <div key={key} className={`text-[10px] px-2 py-1 rounded border flex items-center gap-1.5 max-w-full truncate
                                    ${isVar ? 'bg-purple-500/10 border-purple-500/30 text-purple-200' : 'bg-black/20 border-gray-700/50 text-gray-500'}
                                `}>
                                    <span className="opacity-60">{key}:</span>
                                    <span className="font-mono truncate max-w-[100px]">{valStr}</span>
                                </div>
                            )
                        })}
                        {Object.keys(node.parameters).length > 3 && (
                            <div className="text-[10px] px-2 py-1 rounded border border-gray-800 bg-gray-900/50 text-gray-600">
                                +{Object.keys(node.parameters).length - 3}
                            </div>
                        )}
                    </div>
                  </div>
               </div>
            </div>
          </div>
        );
      })}
    </div>
  );
};

export default PipelineCanvas;