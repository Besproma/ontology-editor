'use client';

import { useEffect, useRef, useState, type ChangeEvent } from 'react';
import { Link } from 'react-router-dom';
import { LeftSidebar } from '@/components/editor/LeftSidebar';
import { EditorCanvas } from '@/components/editor/EditorCanvas';
import { RightPanel } from '@/components/editor/RightPanel';
import { Button } from '@/components/ui/button';
import { Save, Download, ChevronRight, Share2, Grid, Clock, Rocket, Upload, ArrowLeft } from 'lucide-react';
import { type PropertyData, useEditorStore } from '@/store/editorStore';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { resolveNodeColor } from '@/lib/editor-node-color';
import {
  exportModel,
  fetchModelDetail,
  fetchModels,
  importModel,
  publishCurrentSnapshot,
  saveModel,
  type ExportResponse,
  type ModelDetailResponse,
  type RecentModel,
} from '@/lib/api';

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

type BundleDomain = {
  id?: string;
  code?: string;
  name_cn?: string;
  description?: string;
  is_active?: boolean;
};

type BundlePropertyType = {
  id?: string;
  code?: string;
  name_cn?: string;
  prop_cat_code?: string;
  description?: string;
  is_active?: boolean;
};

type BundleRelationType = {
  id?: string;
  code?: string;
  name_cn?: string;
  rel_cat_code?: string;
  description?: string;
  cardinality?: string;
  is_transitive?: boolean;
  is_symmetric?: boolean;
  is_active?: boolean;
};

type BundleMetadata = {
  entity_categories?: BundleEntityCategory[];
  property_categories?: BundlePropertyCategory[];
  business_tags?: BundleBusinessTag[];
  relation_categories?: BundleRelationCategory[];
  domains?: BundleDomain[];
  property_types?: BundlePropertyType[];
  relation_types?: BundleRelationType[];
};

type OntologyEditorWorkspaceProps = {
  showBackButton?: boolean;
};

export function OntologyEditorWorkspace({
  showBackButton = false,
}: OntologyEditorWorkspaceProps) {
  const { nodes, edges, categories, setNodes, setEdges } = useEditorStore();
  const [recentModels, setRecentModels] = useState<RecentModel[]>([]);
  const [currentModelId, setCurrentModelId] = useState<string | null>(null);
  const importInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    const fetchRecentModels = async () => {
      try {
        const models = await fetchModels(10);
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

  useEffect(() => {
    if (nodes.length === 0) {
      return;
    }

    let hasColorChange = false;
    const nextNodes = nodes.map((node) => {
      const resolvedColor = resolveNodeColor(node.type, categories, node.color);
      if (JSON.stringify(node.color) === JSON.stringify(resolvedColor)) {
        return node;
      }

      hasColorChange = true;
      return {
        ...node,
        color: resolvedColor,
      };
    });

    if (hasColorChange) {
      setNodes(nextNodes);
    }
  }, [categories, nodes, setNodes]);

  const refreshRecentModels = async () => {
    const models = await fetchModels(10);
    setRecentModels(models);
  };

  const buildSnapshotPayload = () => {
    const realNodes = nodes.filter((node) => node.type !== 'property');
    const realEdges = edges.filter((edge) => !edge.dashes);
    const timestamp = new Date().toLocaleString('zh-CN', { timeZone: 'Asia/Shanghai' });

    return {
      code: `model-${Date.now()}`,
      name: timestamp,
      status: 'DRAFT',
      nodes: realNodes.map((node) => ({
        id: node.id,
        entity_template_id: node.templateId || null,
        node_name: node.label.replace(/\*/g, ''),
        display_name: node.label.replace(/\*/g, ''),
        style_config: { x: node.x, y: node.y, color: node.color },
        metadata_json: {
          type: node.type,
          description: node.description,
          properties: node.properties || [],
          domainCode: node.domainCode,
          sourceMetadataTableName: node.sourceMetadataTableName,
        },
      })),
      edges: realEdges.map((edge) => ({
        id: edge.id,
        source_node_config_id: edge.from,
        target_node_config_id: edge.to,
        edge_name: edge.label || '新关系',
        style_config: { dashes: edge.dashes, arrows: edge.arrows },
        property_values: {},
        metadata_json: {
          relationCategoryId: edge.relationCategoryId,
          relationTypeCode: edge.relationTypeCode,
          relationTagIds: edge.relationTagIds || [],
          sourcePropCode: edge.sourcePropCode,
          targetPropCode: edge.targetPropCode,
          description: edge.description,
          cardinality: edge.cardinality,
          isTransitive: edge.isTransitive,
          isSymmetric: edge.isSymmetric,
          sourceFilterContent: edge.sourceFilterContent,
          targetFilterContent: edge.targetFilterContent,
          joinConditionContent: edge.joinConditionContent,
          relationAttributes: edge.relationAttributes,
        },
      })),
    };
  };

  const loadModel = async (modelId: string) => {
    try {
      const modelData: ModelDetailResponse = await fetchModelDetail(modelId);
      setCurrentModelId(modelData.id);

      const parsedNodes = (modelData.nodes || []).map((n) => ({
        id: n.id,
        templateId: n.entity_template_id || undefined,
        label: n.display_name || n.node_name || n.id,
        type: n.metadata_col?.type || 'concept',
        x: n.style_config?.x || 0,
        y: n.style_config?.y || 0,
        color: resolveNodeColor(
          n.metadata_col?.type || 'concept',
          categories,
          n.style_config?.color,
        ),
        properties: (n.metadata_col?.properties || []) as PropertyData[],
        description: n.metadata_col?.description || '',
        domainCode: typeof n.metadata_col?.domainCode === 'string' ? n.metadata_col.domainCode : undefined,
        sourceMetadataTableName:
          typeof n.metadata_col?.sourceMetadataTableName === 'string'
            ? n.metadata_col.sourceMetadataTableName
            : undefined,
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
        relationTypeCode: e.metadata_col?.relationTypeCode,
        sourcePropCode: e.metadata_col?.sourcePropCode,
        targetPropCode: e.metadata_col?.targetPropCode,
        description: e.metadata_col?.description,
        cardinality: e.metadata_col?.cardinality,
        isTransitive: e.metadata_col?.isTransitive,
        isSymmetric: e.metadata_col?.isSymmetric,
        sourceFilterContent: e.metadata_col?.sourceFilterContent,
        targetFilterContent: e.metadata_col?.targetFilterContent,
        joinConditionContent: e.metadata_col?.joinConditionContent,
        relationAttributes: e.metadata_col?.relationAttributes,
      }));
      setEdges(parsedEdges);
    } catch (error) {
      console.error(`Failed to load model ${modelId}:`, error);
    }
  };

  const handleSave = async () => {
    try {
      const result = await saveModel(buildSnapshotPayload());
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
      const result: ExportResponse = await exportModel(currentModelId);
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
          domainCode: typeof n.domainCode === 'string' ? n.domainCode : undefined,
          sourceMetadataTableName:
            typeof n.sourceMetadataTableName === 'string' ? n.sourceMetadataTableName : undefined,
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
            : Array.isArray(e.relationTagIds)
              ? e.relationTagIds.map((x) => String(x))
            : Array.isArray(e.relation_tags)
              ? e.relation_tags.map((x) => String(x))
              : undefined,
          relationTypeCode: typeof e.relationTypeCode === 'string' ? e.relationTypeCode : undefined,
          sourcePropCode: typeof e.sourcePropCode === 'string' ? e.sourcePropCode : undefined,
          targetPropCode: typeof e.targetPropCode === 'string' ? e.targetPropCode : undefined,
          description: typeof e.description === 'string' ? e.description : undefined,
          cardinality: typeof e.cardinality === 'string' ? e.cardinality : undefined,
          isTransitive: typeof e.isTransitive === 'boolean' ? e.isTransitive : undefined,
          isSymmetric: typeof e.isSymmetric === 'boolean' ? e.isSymmetric : undefined,
          sourceFilterContent:
            e.sourceFilterContent && typeof e.sourceFilterContent === 'object' && !Array.isArray(e.sourceFilterContent)
              ? e.sourceFilterContent
              : undefined,
          targetFilterContent:
            e.targetFilterContent && typeof e.targetFilterContent === 'object' && !Array.isArray(e.targetFilterContent)
              ? e.targetFilterContent
              : undefined,
          joinConditionContent:
            e.joinConditionContent && typeof e.joinConditionContent === 'object' && !Array.isArray(e.joinConditionContent)
              ? e.joinConditionContent
              : undefined,
          relationAttributes:
            e.relationAttributes && typeof e.relationAttributes === 'object' && !Array.isArray(e.relationAttributes)
              ? e.relationAttributes
              : undefined,
          relation_category_id: e.relation_category_id
            ? String(e.relation_category_id)
            : e.relationCategoryId
              ? String(e.relationCategoryId)
            : e.relation_category
              ? String(e.relation_category)
              : undefined,
        })).filter((e) => e.from_id && e.to_id),
      };

      const result = await importModel(payload);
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
    try {
      const result: ExportResponse = await publishCurrentSnapshot(buildSnapshotPayload());
      setCurrentModelId(result.model_id);
      await refreshRecentModels();
      const dataStr = `data:${result.content_type};charset=utf-8,${encodeURIComponent(result.content)}`;
      const downloadAnchorNode = document.createElement('a');
      downloadAnchorNode.setAttribute('href', dataStr);
      downloadAnchorNode.setAttribute('download', result.filename);
      document.body.appendChild(downloadAnchorNode);
      downloadAnchorNode.click();
      downloadAnchorNode.remove();
      alert('发布成功！已生成 Neo4j 导入文件。');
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
              <Link to="/" className="shrink-0">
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
          <Select value="neo4j" disabled>
            <SelectTrigger disabled className="h-7 w-[98px] border-slate-200 bg-white px-2 text-[11px]">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="neo4j" className="text-[11px]">Neo4j</SelectItem>
            </SelectContent>
          </Select>
          <Button onClick={handlePublish} size="sm" className="h-7 bg-blue-600 px-3 text-[12px] shadow-sm hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-50">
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
