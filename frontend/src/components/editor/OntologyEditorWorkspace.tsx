'use client';

import Link from 'next/link';
import { useEffect, useRef, useState, type ChangeEvent } from 'react';
import { LeftSidebar } from '@/components/editor/LeftSidebar';
import { EditorCanvas } from '@/components/editor/EditorCanvas';
import { RightPanel } from '@/components/editor/RightPanel';
import { Button } from '@/components/ui/button';
import { Save, Download, ChevronRight, Share2, Grid, Clock, Rocket, Upload, ArrowLeft } from 'lucide-react';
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
  metadata_col?: {
    relationCategoryId?: string;
    relationTagIds?: string[];
  };
};

type ModelDetailResponse = {
  id: string;
  status: string;
  nodes?: ModelNodeResponse[];
  edges?: ModelEdgeResponse[];
};

type ExportResponse = {
  model_id: string;
  target: 'neo4j' | 'graphiti' | 'bundle';
  filename: string;
  content_type: string;
  content: string;
};

type BundleEntityCategory = {
  id?: string;
  code?: string;
  name_cn?: string;
  color?: string;
  icon?: string;
  description?: string;
  sort_order?: number;
  is_active?: boolean;
};

type BundlePropertyCategory = {
  id?: string;
  code?: string;
  name_cn?: string;
  color?: string;
  sort_order?: number;
  is_active?: boolean;
};

type BundleBusinessTag = {
  id?: string;
  code?: string;
  name_cn?: string;
  color?: string;
  icon?: string;
  description?: string;
  is_active?: boolean;
};

type BundleRelationCategory = {
  id?: string;
  code?: string;
  name_cn?: string;
  description?: string;
  sort_order?: number;
};

type BundleMetadata = {
  entity_categories?: BundleEntityCategory[];
  property_categories?: BundlePropertyCategory[];
  business_tags?: BundleBusinessTag[];
  relation_categories?: BundleRelationCategory[];
};

type OntologyEditorWorkspaceProps = {
  showBackButton?: boolean;
};

export function OntologyEditorWorkspace({
  showBackButton = false,
}: OntologyEditorWorkspaceProps) {
  const { nodes, edges, setNodes, setEdges } = useEditorStore();
  const [recentModels, setRecentModels] = useState<RecentModel[]>([]);
  const [currentModelId, setCurrentModelId] = useState<string | null>(null);
  const [publishTarget, setPublishTarget] = useState<'neo4j' | 'graphiti'>('neo4j');
  const importInputRef = useRef<HTMLInputElement>(null);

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

  const refreshRecentModels = async () => {
    const response = await fetch('http://127.0.0.1:8000/api/v1/editor/models?limit=10');
    if (!response.ok) return;
    const models: RecentModel[] = await response.json();
    setRecentModels(models);
  };

  const loadModel = async (modelId: string) => {
    try {
      const detailResponse = await fetch(`http://127.0.0.1:8000/api/v1/editor/models/${modelId}`);
      if (!detailResponse.ok) throw new Error('Failed to fetch model details');

      const modelData: ModelDetailResponse = await detailResponse.json();
      setCurrentModelId(modelData.id);

      const parsedNodes = (modelData.nodes || []).map((n) => ({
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

      const parsedEdges = (modelData.edges || []).map((e) => ({
        id: e.id,
        from: e.source_node_config_id,
        to: e.target_node_config_id,
        label: e.edge_name,
        arrows: e.style_config?.arrows || 'to',
        dashes: e.style_config?.dashes || false,
        color: { color: '#94a3b8' },
        relationCategoryId: e.metadata_col?.relationCategoryId,
        relationTagIds: e.metadata_col?.relationTagIds || [],
      }));
      setEdges(parsedEdges);
    } catch (error) {
      console.error(`Failed to load model ${modelId}:`, error);
    }
  };

  const handleSave = async () => {
    try {
      const realNodes = nodes.filter(node => node.type !== 'property');
      const realEdges = edges.filter(edge => !edge.dashes);

      const timestamp = new Date().toLocaleString('zh-CN', { timeZone: 'Asia/Shanghai' });
      const modelPayload = {
        code: `model-${Date.now()}`,
        name: timestamp,
        version: 'v1.0',
        status: 'DRAFT',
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
          metadata_json: {
            relationCategoryId: edge.relationCategoryId,
            relationTagIds: edge.relationTagIds || [],
          }
        }))
      };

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
      setCurrentModelId(result.id);
      alert(`保存成功！时间：${result.save_time}`);
      await refreshRecentModels();
    } catch (error) {
      console.error('保存时发生错误:', error);
      alert('保存失败，请检查网络和后端服务是否正常运行。');
    }
  };

  const handleExport = async () => {
    if (!currentModelId) {
      alert('请先保存图谱后再导出！');
      return;
    }

    try {
      const response = await fetch(`http://127.0.0.1:8000/api/v1/editor/models/${currentModelId}/export?target=bundle`);
      if (!response.ok) {
        throw new Error(`导出失败: ${response.statusText}`);
      }

      const result: ExportResponse = await response.json();
      const dataStr = `data:${result.content_type};charset=utf-8,${encodeURIComponent(result.content)}`;
      const downloadAnchorNode = document.createElement('a');
      downloadAnchorNode.setAttribute('href', dataStr);
      downloadAnchorNode.setAttribute('download', result.filename || 'ontology.bundle.json');
      document.body.appendChild(downloadAnchorNode);
      downloadAnchorNode.click();
      downloadAnchorNode.remove();
    } catch (error) {
      console.error('导出时发生错误:', error);
      alert('导出失败，请检查后端服务是否正常。');
    }
  };

  const handleImportClick = () => {
    importInputRef.current?.click();
  };

  const handleImportFile = async (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;

    try {
      const text = await file.text();
      const parsed = JSON.parse(text) as {
        format?: string;
        model?: { name?: string };
        metadata?: BundleMetadata;
        nodes?: Array<Record<string, unknown>>;
        edges?: Array<Record<string, unknown>>;
      };

      const sourceNodes = Array.isArray(parsed.nodes) ? parsed.nodes : [];
      const sourceEdges = Array.isArray(parsed.edges) ? parsed.edges : [];

      const payload = {
        name: parsed.model?.name ? `${parsed.model.name}-import` : `导入-${new Date().toISOString()}`,
        code: `import-${Date.now()}`,
        status: 'DRAFT',
        metadata: parsed.metadata,
        nodes: sourceNodes.map((n, index) => ({
          id: String(n.id ?? `node-${index}`),
          label: String(n.label ?? n.name ?? n.id ?? `节点-${index}`),
          type: String(n.type ?? n.entity_category ?? 'concept'),
          x: typeof n.x === 'number' ? n.x : undefined,
          y: typeof n.y === 'number' ? n.y : undefined,
          description: String(n.description ?? ''),
          properties: Array.isArray(n.properties) ? n.properties : [],
        })),
        edges: sourceEdges.map((e, index) => ({
          id: String(e.id ?? `edge-${index}`),
          from_id: String(e.from_id ?? e.from ?? ''),
          to_id: String(e.to_id ?? e.to ?? ''),
          label: String(e.label ?? '新关系'),
          arrows: String(e.arrows ?? 'to'),
          dashes: Boolean(e.dashes),
          relation_tag_ids: Array.isArray(e.relation_tag_ids)
            ? e.relation_tag_ids.map((x) => String(x))
            : Array.isArray(e.relation_tags)
              ? e.relation_tags.map((x) => String(x))
              : undefined,
          relation_category_id: e.relation_category_id
            ? String(e.relation_category_id)
            : e.relation_category
              ? String(e.relation_category)
              : undefined,
        })).filter((e) => e.from_id && e.to_id),
      };

      const response = await fetch('http://127.0.0.1:8000/api/v1/editor/models/import', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(payload),
      });

      if (!response.ok) {
        throw new Error(`导入失败: ${response.statusText}`);
      }

      const result: { id: string } = await response.json();
      await refreshRecentModels();
      await loadModel(result.id);
      alert('导入成功！');
    } catch (error) {
      console.error('导入时发生错误:', error);
      alert('导入失败，请确认文件格式正确。');
    } finally {
      event.target.value = '';
    }
  };

  const handleShare = () => {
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
      const response = await fetch(`http://127.0.0.1:8000/api/v1/editor/models/${currentModelId}/publish?target=${publishTarget}`, {
        method: 'POST'
      });

      if (!response.ok) {
        throw new Error(`发布失败: ${response.statusText}`);
      }

      const result: ExportResponse = await response.json();
      const dataStr = `data:${result.content_type};charset=utf-8,${encodeURIComponent(result.content)}`;
      const downloadAnchorNode = document.createElement('a');
      downloadAnchorNode.setAttribute('href', dataStr);
      downloadAnchorNode.setAttribute('download', result.filename);
      document.body.appendChild(downloadAnchorNode);
      downloadAnchorNode.click();
      downloadAnchorNode.remove();
      alert(`发布成功！已生成 ${publishTarget.toUpperCase()} 导入文件。`);
    } catch (e) {
      console.error('发布时发生错误:', e);
      alert('发布失败，请检查网络和后端服务。');
    }
  };

  return (
    <div className="flex h-screen w-full flex-col overflow-hidden bg-slate-50 font-sans">
      <header className="z-20 flex h-12 shrink-0 items-center justify-between border-b border-slate-200 bg-white px-4">
        <div className="flex items-center gap-3">
          {showBackButton ? (
            <>
              <Link href="/" className="shrink-0">
                <Button variant="ghost" size="sm" className="h-7 gap-1.5 px-2 text-[12px] text-slate-600 hover:bg-slate-100 hover:text-slate-900">
                  <ArrowLeft className="h-3.5 w-3.5" />
                  返回主页
                </Button>
              </Link>
              <div className="h-4 w-px bg-slate-200" />
            </>
          ) : null}
          <div className="flex items-center gap-1.5 rounded px-2 py-1 transition-colors hover:bg-slate-100">
            <div className="flex h-5 w-5 items-center justify-center rounded bg-blue-600 text-white shadow-sm">
              <Grid className="h-3 w-3" />
            </div>
            <h1 className="text-[13px] font-semibold tracking-tight text-slate-800">
              本体编辑器
            </h1>
          </div>

          <div className="h-4 w-px bg-slate-200" />

          <div className="flex items-center text-[12px] font-medium text-slate-500">
            <span className="cursor-pointer px-1 transition-colors hover:text-slate-800">采购域</span>
            <ChevronRight className="mx-0.5 h-3 w-3 text-slate-300" />
            <span className="px-1 font-semibold text-slate-800">采购本体建模</span>
          </div>
        </div>

        <div className="flex items-center gap-1.5">
          <div className="mr-2 flex items-center text-[12px]">
            <Clock className="mr-1.5 h-3.5 w-3.5 text-slate-400" />
            <Select
              value={currentModelId || ''}
              onValueChange={(val) => {
                if (val) loadModel(val);
              }}
            >
              <SelectTrigger className="h-7 w-[200px] border-transparent bg-slate-50 text-slate-600 shadow-none hover:bg-slate-100 focus:ring-0">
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
                    <SelectItem key={model.id} value={model.id} className="cursor-pointer text-[12px]">
                      <div className="flex items-center gap-2">
                        <span className="font-semibold text-blue-600">{model.save_time}</span>
                      </div>
                    </SelectItem>
                  ))
                )}
              </SelectContent>
            </Select>
          </div>

          <div className="mx-1 h-4 w-px bg-slate-200" />
          <Button onClick={handleExport} variant="ghost" size="sm" className="h-7 px-2.5 text-[12px] text-slate-600 hover:bg-slate-100 hover:text-slate-900">
            <Download className="mr-1 h-3.5 w-3.5" />
            导出
          </Button>
          <Button onClick={handleImportClick} variant="ghost" size="sm" className="h-7 px-2.5 text-[12px] text-slate-600 hover:bg-slate-100 hover:text-slate-900">
            <Upload className="mr-1 h-3.5 w-3.5" />
            导入
          </Button>
          <Button onClick={handleShare} variant="ghost" size="sm" className="h-7 px-2.5 text-[12px] text-slate-600 hover:bg-slate-100 hover:text-slate-900">
            <Share2 className="mr-1 h-3.5 w-3.5" />
            分享
          </Button>
          <div className="mx-1 h-4 w-px bg-slate-200" />
          <Button onClick={handleSave} variant="outline" size="sm" className="h-7 border-blue-200 px-3 text-[12px] text-blue-700 hover:bg-blue-50">
            <Save className="mr-1 h-3.5 w-3.5" />
            保存
          </Button>
          <Select value={publishTarget} onValueChange={(value) => setPublishTarget(value as 'neo4j' | 'graphiti')}>
            <SelectTrigger className="h-7 w-[98px] border-slate-200 bg-white px-2 text-[11px]">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="neo4j" className="text-[11px]">Neo4j</SelectItem>
              <SelectItem value="graphiti" className="text-[11px]">Graphiti</SelectItem>
            </SelectContent>
          </Select>
          <Button onClick={handlePublish} disabled={!currentModelId} size="sm" className="h-7 bg-blue-600 px-3 text-[12px] shadow-sm hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-50">
            <Rocket className="mr-1 h-3.5 w-3.5" />
            发布
          </Button>
        </div>
      </header>

      <main className="relative flex w-full flex-1 overflow-hidden">
        <LeftSidebar />
        <EditorCanvas />
        <RightPanel />
      </main>

      <input
        ref={importInputRef}
        type="file"
        accept=".json,application/json"
        className="hidden"
        onChange={handleImportFile}
      />
    </div>
  );
}
