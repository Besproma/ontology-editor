'use client';

import { useEffect, useState } from 'react';
import { LeftSidebar } from '@/components/editor/LeftSidebar';
import { EditorCanvas } from '@/components/editor/EditorCanvas';
import { RightPanel } from '@/components/editor/RightPanel';
import { AgentChatPanel } from '@/components/editor/AgentChatPanel';
import { Button } from '@/components/ui/button';
import { Save, Download, ChevronRight, Share2, Grid, Clock, Rocket } from 'lucide-react';
import { useEditorStore } from '@/store/editorStore';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';

type RecentModel = {
  id: string;
  save_time: string;
  status: string;
};

type ModelNodeResponse = {
  id: string;
  display_name: string;
  style_config?: {
    x?: number;
    y?: number;
    color?: unknown;
  };
  metadata_col?: {
    type?: string;
    properties?: unknown[];
    description?: string;
  };
};

type ModelEdgeResponse = {
  id: string;
  source_node_config_id: string;
  target_node_config_id: string;
  edge_name?: string;
  style_config?: {
    arrows?: string;
    dashes?: boolean;
  };
};

type ModelDetailResponse = {
  id: string;
  status: string;
  nodes?: ModelNodeResponse[];
  edges?: ModelEdgeResponse[];
};

export default function Home() {
  const { nodes, edges, setNodes, setEdges } = useEditorStore();
  const [recentModels, setRecentModels] = useState<RecentModel[]>([]);
  const [currentModelId, setCurrentModelId] = useState<string | null>(null);

  // Load the recent models on mount
  useEffect(() => {
    const fetchRecentModels = async () => {
      try {
        const response = await fetch('http://127.0.0.1:8000/api/v1/editor/models?limit=10');
        if (!response.ok) throw new Error('Failed to fetch models');

        const models: RecentModel[] = await response.json();
        setRecentModels(models);

        if (models && models.length > 0) {
          loadModel(models[0].id);
        }
      } catch (error) {
        console.error('Failed to load recent models:', error);
      }
    };

    fetchRecentModels();
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const [currentModelStatus, setCurrentModelStatus] = useState<string>('DRAFT');

  const loadModel = async (modelId: string) => {
    try {
      const detailResponse = await fetch(`http://127.0.0.1:8000/api/v1/editor/models/${modelId}`);
      if (!detailResponse.ok) throw new Error('Failed to fetch model details');

      const modelData: ModelDetailResponse = await detailResponse.json();
      setCurrentModelId(modelData.id);
      setCurrentModelStatus(modelData.status);

      // Parse nodes
      if (modelData.nodes && modelData.nodes.length > 0) {
        const parsedNodes = modelData.nodes.map((n) => ({
          id: n.id,
          label: n.display_name,
          type: n.metadata_col?.type || 'concept',
          x: n.style_config?.x || 0,
          y: n.style_config?.y || 0,
          color: n.style_config?.color,
          properties: n.metadata_col?.properties || [],
          description: n.metadata_col?.description || '',
          shape: 'box',
          shapeProperties: { borderRadius: 24 },
          font: { color: '#0f172a', multi: false },
          isExpanded: false
        }));
        setNodes(parsedNodes);
      }

      // Parse edges
      if (modelData.edges && modelData.edges.length > 0) {
        const parsedEdges = modelData.edges.map((e) => ({
          id: e.id,
          from: e.source_node_config_id,
          to: e.target_node_config_id,
          label: e.edge_name,
          arrows: e.style_config?.arrows || 'to',
          dashes: e.style_config?.dashes || false,
          color: { color: '#94a3b8' }
        }));
        setEdges(parsedEdges);
      }
    } catch (error) {
      console.error(`Failed to load model ${modelId}:`, error);
    }
  };

  const handleSave = async () => {
    try {
      // 组装符合后端接口的模型数据
      // 过滤掉临时的属性子节点（type === 'property'），它们只是画布上的可视化辅助
      const realNodes = nodes.filter(node => node.type !== 'property');
      // 过滤掉属性虚线连线（dashes === true 且目标是属性子节点）
      const realEdges = edges.filter(edge => !edge.dashes);

      const timestamp = new Date().toLocaleString('zh-CN', { timeZone: 'Asia/Shanghai' });
      const modelPayload = {
        code: `model-${Date.now()}`,
        name: timestamp,
        version: "v1.0",
        status: "DRAFT",
        nodes: realNodes.map(node => ({
          id: node.id,
          entity_template_id: null,
          node_name: node.label.replace(/\*/g, ''),
          display_name: node.label.replace(/\*/g, ''),
          style_config: { x: node.x, y: node.y, color: node.color },
          metadata_json: { properties: node.properties, description: node.description, type: node.type }
        })),
        edges: realEdges.map(edge => ({
          id: edge.id,
          source_node_config_id: edge.from,
          target_node_config_id: edge.to,
          edge_name: edge.label || '新关系',
          style_config: { dashes: edge.dashes, arrows: edge.arrows },
          property_values: {},
          metadata_json: {}
        }))
      };

      console.log('正在保存到后端...', modelPayload);

      const response = await fetch('http://127.0.0.1:8000/api/v1/editor/models', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(modelPayload)
      });

      if (!response.ok) {
        throw new Error(`保存失败: ${response.statusText}`);
      }

      const result = await response.json();
      console.log('保存成功响应:', result);
      setCurrentModelId(result.id);
      setCurrentModelStatus('DRAFT');
      alert(`保存成功！时间：${result.save_time}`);

      // 重新拉取最新的保存列表
      const refreshResponse = await fetch('http://127.0.0.1:8000/api/v1/editor/models?limit=10');
      if (refreshResponse.ok) {
        const models = await refreshResponse.json();
        setRecentModels(models);
      }

    } catch (error) {
      console.error('保存时发生错误:', error);
      alert('保存失败，请检查网络和后端服务是否正常运行。');
    }
  };

  const handleExport = () => {
    const dataStr = "data:text/json;charset=utf-8," + encodeURIComponent(JSON.stringify({ nodes, edges }, null, 2));
    const downloadAnchorNode = document.createElement('a');
    downloadAnchorNode.setAttribute("href", dataStr);
    downloadAnchorNode.setAttribute("download", "ontology_export.json");
    document.body.appendChild(downloadAnchorNode);
    downloadAnchorNode.click();
    downloadAnchorNode.remove();
  };

  const handleShare = () => {
    // 模拟分享操作
    const url = window.location.href;
    navigator.clipboard.writeText(url).then(() => {
      alert('链接已复制到剪贴板，快去分享吧！');
    }).catch(err => {
      console.error('复制失败:', err);
    });
  };

  const handlePublish = async () => {
    if (!currentModelId) {
      alert('请先保存图谱后再发布！');
      return;
    }

    try {
      const response = await fetch(`http://127.0.0.1:8000/api/v1/editor/models/${currentModelId}/publish`, {
        method: 'POST'
      });

      if (!response.ok) {
        throw new Error(`发布失败: ${response.statusText}`);
      }

      const result = await response.json();
      setCurrentModelStatus('PUBLISHED');

      const cypher = result.metadata_col?.generated_cypher;
      if (cypher) {
        console.log("生成的图模型 DDL/Cypher:\n", cypher);
        alert(`发布成功！\n图谱模型已锁定生效。\n\n生成了图数据库 Cypher 模型，详情请见控制台(Console)。`);
      } else {
        alert('发布成功！图谱模型已锁定生效。');
      }

    } catch (e) {
      console.error('发布时发生错误:', e);
      alert('发布失败，请检查网络和后端服务。');
    }
  };

  return (
    <div className="flex flex-col h-screen w-full bg-slate-50 overflow-hidden font-sans">
      {/* 轻量化 Header */}
      <header className="h-12 bg-white flex items-center justify-between px-4 shrink-0 z-20 border-b border-slate-200">
        {/* Left: Minimal Logo & Breadcrumbs */}
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-1.5 px-2 py-1 rounded hover:bg-slate-100 cursor-pointer transition-colors">
            <div className="w-5 h-5 bg-blue-600 rounded flex items-center justify-center text-white shadow-sm">
              <Grid className="w-3 h-3" />
            </div>
            <h1 className="font-semibold text-[13px] text-slate-800 tracking-tight">
              本体编辑器
            </h1>
          </div>

          <div className="h-4 w-px bg-slate-200" />

          <div className="flex items-center text-[12px] text-slate-500 font-medium">
            <span className="hover:text-slate-800 cursor-pointer transition-colors px-1">采购域</span>
            <ChevronRight className="w-3 h-3 mx-0.5 text-slate-300" />
            <span className="text-slate-800 font-semibold px-1">采购本体建模</span>
          </div>
        </div>
        
        {/* Right: Minimal Actions */}
        <div className="flex items-center gap-1.5">
          {/* 版本历史选择器移到右侧操作区，使其更像是一个工具 */}
          <div className="flex items-center text-[12px] mr-2">
            <Clock className="w-3.5 h-3.5 mr-1.5 text-slate-400" />
            <Select
              value={currentModelId || ''}
              onValueChange={(val) => {
                if (val) loadModel(val);
              }}
            >
              <SelectTrigger className="h-7 border-transparent bg-slate-50 hover:bg-slate-100 shadow-none text-slate-600 focus:ring-0 w-[200px]">
                <SelectValue placeholder="加载历史记录...">
                  {currentModelId ? (
                    <span className="flex items-center gap-1.5">
                      <span>{recentModels.find(m => m.id === currentModelId)?.save_time || ''}</span>
                    </span>
                  ) : '加载历史记录...'}
                </SelectValue>
              </SelectTrigger>
              <SelectContent>
                {recentModels.length === 0 ? (
                  <SelectItem value="empty" disabled className="text-[12px] text-slate-400">暂无保存记录</SelectItem>
                ) : (
                  recentModels.map(model => (
                    <SelectItem key={model.id} value={model.id} className="text-[12px] cursor-pointer">
                      <div className="flex items-center gap-2">
                        <span className="font-semibold text-blue-600">{model.save_time}</span>
                      </div>
                    </SelectItem>
                  ))
                )}
              </SelectContent>
            </Select>
          </div>

          <div className="h-4 w-px bg-slate-200 mx-1" />
          <Button onClick={handleExport} variant="ghost" size="sm" className="h-7 text-[12px] px-2.5 text-slate-600 hover:text-slate-900 hover:bg-slate-100">
            <Download className="w-3.5 h-3.5 mr-1" />
            导出
          </Button>
          <Button onClick={handleShare} variant="ghost" size="sm" className="h-7 text-[12px] px-2.5 text-slate-600 hover:text-slate-900 hover:bg-slate-100">
            <Share2 className="w-3.5 h-3.5 mr-1" />
            分享
          </Button>
          <div className="h-4 w-px bg-slate-200 mx-1" />
          <Button onClick={handleSave} variant="outline" size="sm" className="h-7 text-[12px] px-3 border-blue-200 text-blue-700 hover:bg-blue-50">
            <Save className="w-3.5 h-3.5 mr-1" />
            保存
          </Button>
          <Button onClick={handlePublish} disabled={!currentModelId || currentModelStatus === 'PUBLISHED'} size="sm" className="h-7 text-[12px] px-3 bg-blue-600 hover:bg-blue-700 shadow-sm disabled:opacity-50 disabled:cursor-not-allowed">
            <Rocket className="w-3.5 h-3.5 mr-1" />
            发布
          </Button>
        </div>
      </header>

      {/* Main Workspace */}
      <main className="flex-1 flex overflow-hidden w-full relative">
        <LeftSidebar />
        <EditorCanvas />
        <RightPanel />
        
        {/* Agent 悬浮对话框 */}
        <AgentChatPanel />
      </main>
    </div>
  );
}
