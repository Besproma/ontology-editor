import { type PropertyData, useEditorStore } from '@/store/editorStore';
import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import { Plus, Trash2, Link as LinkIcon, Database, Trash, Tag, Settings, ChevronDown, ChevronRight, ArrowRight } from 'lucide-react';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { useEffect, useState, type ChangeEvent, type ReactNode } from 'react';
import {
  fetchBusinessTags,
  fetchDomains,
  fetchPropertyCategories,
  fetchPropertyTypes,
  fetchRelationCategories,
  fetchRelationTypes,
  type DomainCatalog,
  type PropertyTypeCatalog,
  type RelationTypeCatalog,
} from '@/lib/api';
import { PropertyMetadataManagerModal } from './PropertyMetadataManagerModal';

// 采用 UUID 生成随机 ID，替代 Date.now()，避免 eslint react-hooks/purity 报错
const generatePropId = () => {
  return `prop-${Math.random().toString(36).substr(2, 9)}`;
};

const resolvePropertyRef = (propertyNodeId: string) => {
  const marker = '-prop-';
  const splitIndex = propertyNodeId.lastIndexOf(marker);
  if (splitIndex < 0) return null;

  const parentId = propertyNodeId.slice(0, splitIndex);
  const propIndexStr = propertyNodeId.slice(splitIndex + marker.length);
  const propIndex = Number(propIndexStr);
  if (!Number.isInteger(propIndex) || propIndex < 0) return null;

  return { parentId, propIndex };
};

const PROPERTY_TYPE_OPTIONS = [
  { value: 'string', label: 'String' },
  { value: 'number', label: 'Number' },
  { value: 'boolean', label: 'Boolean' },
  { value: 'date', label: 'Date' },
  { value: 'enum', label: 'Enum' },
];

const getPropertyTypeLabel = (value?: string) =>
  PROPERTY_TYPE_OPTIONS.find((option) => option.value === value)?.label || value || '未设置类型';

const TEXTAREA_CLASS_NAME =
  'min-h-[92px] w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-[12px] leading-5 text-slate-700 outline-none transition-colors placeholder:text-slate-400 focus:border-blue-500 focus:ring-2 focus:ring-blue-100';
const COMPACT_INPUT_CLASS_NAME =
  'h-8 text-[12px] bg-white border-slate-200 focus-visible:bg-white';
const COMPACT_SELECT_CLASS_NAME =
  'h-8 text-[12px] bg-white border-slate-200';
const INSPECTOR_SECTION_CLASS_NAME =
  'rounded-xl border border-slate-200 bg-slate-50/70 p-3.5 space-y-3';
const INSPECTOR_LABEL_CLASS_NAME = 'text-[11px] font-semibold text-slate-600';
const INSPECTOR_HINT_CLASS_NAME = 'text-[10px] leading-4 text-slate-400';

const formatJsonObject = (value?: Record<string, unknown>) => {
  if (!value || Object.keys(value).length === 0) {
    return '';
  }
  return JSON.stringify(value, null, 2);
};

type EdgeJsonField = 'sourceFilterContent' | 'targetFilterContent' | 'joinConditionContent' | 'relationAttributes';

type InspectorSectionProps = {
  title: string;
  description?: string;
  children: ReactNode;
};

function InspectorSection({ title, description, children }: InspectorSectionProps) {
  return (
    <section className={INSPECTOR_SECTION_CLASS_NAME}>
      <div className="space-y-1">
        <div className="flex items-center gap-2">
          <span className="h-2 w-2 rounded-full bg-slate-300" />
          <h3 className="text-[12px] font-semibold text-slate-800">{title}</h3>
        </div>
        {description ? <p className={INSPECTOR_HINT_CLASS_NAME}>{description}</p> : null}
      </div>
      {children}
    </section>
  );
}

type RelationEndpointCardProps = {
  role: string;
  nodeLabel: string;
  propertyLabel: string;
  propertyValue?: string;
  propertyOptions: PropertyData[];
  tone: 'blue' | 'emerald';
  onPropertyChange: (value: string | null) => void;
};

function RelationEndpointCard({
  role,
  nodeLabel,
  propertyLabel,
  propertyValue,
  propertyOptions,
  tone,
  onPropertyChange,
}: RelationEndpointCardProps) {
  const toneStyles = tone === 'emerald'
    ? {
        wrapper: 'border-emerald-100 bg-gradient-to-br from-white to-emerald-50/80',
        role: 'text-emerald-700',
        chip: 'border-emerald-200 bg-white text-emerald-700',
      }
    : {
        wrapper: 'border-blue-100 bg-gradient-to-br from-white to-blue-50/80',
        role: 'text-blue-700',
        chip: 'border-blue-200 bg-white text-blue-700',
      };

  return (
    <div className={`rounded-xl border p-3 ${toneStyles.wrapper}`}>
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <div className={`text-[10px] font-semibold uppercase tracking-[0.14em] ${toneStyles.role}`}>{role}</div>
          <div className="mt-1 break-words text-[12px] font-semibold text-slate-800">{nodeLabel}</div>
        </div>
        <span className={`rounded-full border px-2 py-0.5 text-[10px] font-medium ${toneStyles.chip}`}>
          {propertyLabel}
        </span>
      </div>

      <div className="mt-3 space-y-1.5">
        <label className="text-[10px] font-semibold text-slate-500">关联属性</label>
        <Select value={propertyValue || 'none'} onValueChange={onPropertyChange}>
          <SelectTrigger className="h-8 w-full text-[12px] bg-white/90 border-slate-200">
            <SelectValue placeholder="选择关联属性" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="none" className="text-[11px]">自动选择</SelectItem>
            {propertyOptions.map((prop) => (
              <SelectItem key={prop.id} value={prop.id} className="text-[11px]">
                {prop.name}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      <div className="mt-2 text-[10px] text-slate-400">
        未指定时，保存时按实体属性默认映射。
      </div>
    </div>
  );
}

const parseJsonObject = (raw: string) => {
  const trimmed = raw.trim();
  if (!trimmed) {
    return { value: undefined as Record<string, unknown> | undefined, error: null };
  }

  try {
    const parsed = JSON.parse(trimmed) as unknown;
    if (parsed === null) {
      return { value: undefined as Record<string, unknown> | undefined, error: null };
    }
    if (typeof parsed !== 'object' || Array.isArray(parsed)) {
      return { value: undefined as Record<string, unknown> | undefined, error: '请填写 JSON 对象。' };
    }
    return { value: parsed as Record<string, unknown>, error: null };
  } catch {
    return { value: undefined as Record<string, unknown> | undefined, error: 'JSON 格式错误。' };
  }
};

export function RightPanel() {
  const [isMetadataManagerOpen, setIsMetadataManagerOpen] = useState(false);
  const [edgeTagDraft, setEdgeTagDraft] = useState<{ edgeId: string | null; value: string }>({
    edgeId: null,
    value: '',
  });
  const [expandedPropertiesByNode, setExpandedPropertiesByNode] = useState<Record<string, Record<string, boolean>>>({});
  const [propertyJsonErrors, setPropertyJsonErrors] = useState<Record<string, string | null>>({});
  const [edgeJsonErrors, setEdgeJsonErrors] = useState<Record<string, string | null>>({});
  const [domains, setDomains] = useState<DomainCatalog[]>([]);
  const [propertyTypeCatalogs, setPropertyTypeCatalogs] = useState<PropertyTypeCatalog[]>([]);
  const [relationTypeCatalogs, setRelationTypeCatalogs] = useState<RelationTypeCatalog[]>([]);
  const [metadataLoadError, setMetadataLoadError] = useState<string | null>(null);

  const {
    nodes,
    edges,
    selectedNodeId,
    selectedEdgeId,
    updateNodeData,
    updateEdgeData,
    deleteNode,
    deleteEdge,
    categories,
    propertyCategories,
    businessTags,
    relationCategories,
    setPropertyCategories,
    setBusinessTags,
    setRelationCategories,
  } = useEditorStore();
  const selectedNode = selectedNodeId ? nodes.find((node) => node.id === selectedNodeId) : null;

  // 加载属性/关系元数据
  useEffect(() => {
    const loadMetadata = async () => {
      const loaders = [
        { label: '属性分类', load: fetchPropertyCategories, apply: setPropertyCategories },
        { label: '业务标签', load: fetchBusinessTags, apply: setBusinessTags },
        { label: '关系分类', load: fetchRelationCategories, apply: setRelationCategories },
        { label: '业务域', load: fetchDomains, apply: setDomains },
        { label: '属性类型', load: fetchPropertyTypes, apply: setPropertyTypeCatalogs },
        { label: '关系类型', load: fetchRelationTypes, apply: setRelationTypeCatalogs },
      ] as const;

      const results = await Promise.allSettled(loaders.map((item) => item.load()));
      const failedLabels: string[] = [];

      results.forEach((result, index) => {
        const loader = loaders[index];
        if (result.status === 'fulfilled') {
          loader.apply(result.value as never);
          return;
        }
        failedLabels.push(loader.label);
        console.error(`Failed to load ${loader.label}:`, result.reason);
      });

      setMetadataLoadError(
        failedLabels.length > 0
          ? `部分目录加载失败：${failedLabels.join('、')}。未加载项会回退为当前值显示。`
          : null,
      );
    };
    void loadMetadata();
  }, [setPropertyCategories, setBusinessTags, setRelationCategories]);

  const renderMetadataLoadNotice = () =>
    metadataLoadError ? (
      <div className="rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-[11px] leading-5 text-amber-800">
        {metadataLoadError}
      </div>
    ) : null;

  const getPropertyCategoryCode = (categoryId?: string) =>
    categoryId ? propertyCategories.find((category) => category.id === categoryId)?.code : undefined;

  const getRelationCategoryCode = (categoryId?: string) =>
    categoryId ? relationCategories.find((category) => category.id === categoryId)?.code : undefined;

  const getPropertyTypeOptions = (categoryId?: string, currentCode?: string) => {
    const categoryCode = getPropertyCategoryCode(categoryId);
    const filtered = categoryCode
      ? propertyTypeCatalogs.filter((item) => item.prop_cat_code === categoryCode)
      : propertyTypeCatalogs;
    const base = filtered.length > 0 ? filtered : propertyTypeCatalogs;
    if (!currentCode || base.some((item) => item.code === currentCode)) {
      return base;
    }
    return [
      {
        id: `current-${currentCode}`,
        code: currentCode,
        name_cn: currentCode,
        prop_cat_code: categoryCode || '',
        description: '当前值',
        is_active: true,
      },
      ...base,
    ];
  };

  const getRelationTypeOptions = (categoryId?: string, currentCode?: string) => {
    const categoryCode = getRelationCategoryCode(categoryId);
    const filtered = categoryCode
      ? relationTypeCatalogs.filter((item) => item.rel_cat_code === categoryCode)
      : relationTypeCatalogs;
    const base = filtered.length > 0 ? filtered : relationTypeCatalogs;
    if (!currentCode || base.some((item) => item.code === currentCode)) {
      return base;
    }
    return [
      {
        id: `current-${currentCode}`,
        code: currentCode,
        name_cn: currentCode,
        rel_cat_code: categoryCode || '',
        description: '当前值',
        cardinality: 'N:N',
        is_transitive: false,
        is_symmetric: false,
        is_active: true,
      },
      ...base,
    ];
  };

  const getDomainOptions = (currentCode?: string) => {
    if (!currentCode || domains.some((item) => item.code === currentCode)) {
      return domains;
    }
    return [
      {
        id: `current-${currentCode}`,
        code: currentCode,
        name_cn: currentCode,
        description: '当前值',
        is_active: true,
      },
      ...domains,
    ];
  };

  const updatePropertyData = (targetNodeId: string, index: number, updates: Partial<PropertyData>) => {
    const targetNode = nodes.find((node) => node.id === targetNodeId);
    if (!targetNode?.properties) return;

    const nextProps = [...targetNode.properties];
    const currentProp = nextProps[index];
    if (!currentProp) return;

    nextProps[index] = { ...currentProp, ...updates };
    updateNodeData(targetNodeId, { properties: nextProps, isExpanded: false });
  };

  if (selectedEdgeId) {
    const selectedEdge = edges.find((e) => e.id === selectedEdgeId);
    if (!selectedEdge) return null;

    const sourceNode = nodes.find((n) => n.id === selectedEdge.from);
    const targetNode = nodes.find((n) => n.id === selectedEdge.to);
    const sourcePropertyOptions = sourceNode?.properties || [];
    const targetPropertyOptions = targetNode?.properties || [];
    const edgeTagIds = selectedEdge.relationTagIds || [];
    const edgeTagInput = edgeTagDraft.edgeId === selectedEdgeId ? edgeTagDraft.value : '';
    const sourceNodeName = sourceNode?.label.replace(/\*/g, '') || '未识别源节点';
    const targetNodeName = targetNode?.label.replace(/\*/g, '') || '未识别目标节点';
    const relationCategoryName = selectedEdge.relationCategoryId
      ? relationCategories.find((cat) => cat.id === selectedEdge.relationCategoryId)?.name_cn || selectedEdge.relationCategoryId
      : '未设置分类';
    const sourcePropertyName = selectedEdge.sourcePropCode
      ? sourcePropertyOptions.find((prop) => prop.id === selectedEdge.sourcePropCode)?.name || selectedEdge.sourcePropCode
      : '自动选择';
    const targetPropertyName = selectedEdge.targetPropCode
      ? targetPropertyOptions.find((prop) => prop.id === selectedEdge.targetPropCode)?.name || selectedEdge.targetPropCode
      : '自动选择';
    const sourcePropValue = sourcePropertyOptions.some((prop) => prop.id === selectedEdge.sourcePropCode)
      ? selectedEdge.sourcePropCode
      : 'none';
    const targetPropValue = targetPropertyOptions.some((prop) => prop.id === selectedEdge.targetPropCode)
      ? selectedEdge.targetPropCode
      : 'none';

    const updateSelectedEdge = (updates: Partial<typeof selectedEdge>) => {
      updateEdgeData(selectedEdge.id, updates);
    };

    const getEdgeJsonErrorKey = (field: EdgeJsonField) => `${selectedEdge.id}:${field}`;
    const relationTypeOptions = getRelationTypeOptions(
      selectedEdge.relationCategoryId,
      selectedEdge.relationTypeCode,
    );
    const selectedRelationType = relationTypeOptions.find((item) => item.code === selectedEdge.relationTypeCode);

    const setEdgeTagInput = (value: string) => {
      setEdgeTagDraft({ edgeId: selectedEdgeId, value });
    };

    const addEdgeTag = () => {
      const normalized = edgeTagInput.trim();
      if (!normalized) return;
      if (edgeTagIds.includes(normalized)) {
        setEdgeTagInput('');
        return;
      }
      updateSelectedEdge({ relationTagIds: [...edgeTagIds, normalized] });
      setEdgeTagInput('');
    };

    const removeEdgeTag = (tagId: string) => {
      updateSelectedEdge({ relationTagIds: edgeTagIds.filter((id) => id !== tagId) });
    };

    const handleEdgeJsonBlur = (field: EdgeJsonField, rawValue: string, target: HTMLTextAreaElement) => {
      const parsed = parseJsonObject(rawValue);
      if (parsed.error) {
        setEdgeJsonErrors((current) => ({ ...current, [getEdgeJsonErrorKey(field)]: parsed.error }));
        return;
      }

      updateSelectedEdge({ [field]: parsed.value } as Partial<typeof selectedEdge>);
      setEdgeJsonErrors((current) => ({ ...current, [getEdgeJsonErrorKey(field)]: null }));
      target.value = formatJsonObject(parsed.value);
    };

    const renderEdgeJsonEditor = (
      field: EdgeJsonField,
      title: string,
      placeholder: string,
      hint: string,
    ) => {
      const error = edgeJsonErrors[getEdgeJsonErrorKey(field)];
      return (
        <div className="space-y-1.5 rounded-lg border border-slate-200 bg-white p-3">
          <div className="flex items-center justify-between gap-2">
            <label className="text-[11px] font-semibold text-slate-700">{title}</label>
            <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[10px] text-slate-500">JSON</span>
          </div>
          <textarea
            key={`edge-json-${field}-${selectedEdge.id}-${formatJsonObject(selectedEdge[field])}`}
            defaultValue={formatJsonObject(selectedEdge[field])}
            onBlur={(e) => handleEdgeJsonBlur(field, e.target.value, e.target)}
            placeholder={placeholder}
            className={TEXTAREA_CLASS_NAME}
          />
          {error ? (
            <p className="text-[10px] text-red-500">{error}</p>
          ) : (
            <p className={INSPECTOR_HINT_CLASS_NAME}>{hint}</p>
          )}
        </div>
      );
    };

    return (
      <aside className="w-72 border-l bg-white flex flex-col h-full overflow-hidden shadow-sm z-20 shrink-0">
        <div className="px-4 py-3 border-b border-slate-100 flex items-center shrink-0 bg-slate-50/50">
          <LinkIcon className="w-3.5 h-3.5 text-blue-500 mr-2" />
          <span className="text-[11px] font-bold text-slate-500 uppercase tracking-wider">关系检查器</span>
        </div>

        <div className="p-4 flex-1 space-y-5 overflow-y-auto">
          {renderMetadataLoadNotice()}
          <section className="rounded-xl border border-blue-100 bg-gradient-to-br from-slate-50 to-blue-50/80 p-3.5">
            <div className="flex items-start justify-between gap-3">
              <div>
                <div className="text-[10px] font-semibold uppercase tracking-[0.16em] text-slate-400">关系摘要</div>
                <div className="mt-1 text-[14px] font-semibold text-slate-800 break-words">
                  {selectedEdge.label || '未命名关系'}
                </div>
              </div>
              <span className="rounded-full border border-blue-200 bg-white px-2.5 py-1 text-[10px] font-semibold text-blue-700">
                {selectedEdge.cardinality || 'N:N'}
              </span>
            </div>
            <div className="mt-3 flex items-center justify-between gap-2">
              <div className="min-w-0 flex-1 rounded-lg border border-slate-200 bg-white px-3 py-2">
                <div className="text-[10px] uppercase tracking-[0.14em] text-slate-400">源端</div>
                <div className="mt-1 truncate text-[12px] font-semibold text-slate-700">{sourceNodeName}</div>
              </div>
              <ArrowRight className="h-4 w-4 shrink-0 text-slate-300" />
              <div className="min-w-0 flex-1 rounded-lg border border-slate-200 bg-white px-3 py-2">
                <div className="text-[10px] uppercase tracking-[0.14em] text-slate-400">目标端</div>
                <div className="mt-1 truncate text-[12px] font-semibold text-slate-700">{targetNodeName}</div>
              </div>
            </div>
            <div className="mt-3 flex flex-wrap gap-1.5">
              <span className="rounded-full bg-white px-2 py-1 text-[10px] text-slate-600 border border-slate-200">
                分类: {relationCategoryName}
              </span>
              {selectedEdge.relationTypeCode ? (
                <span className="rounded-full bg-white px-2 py-1 text-[10px] text-slate-600 border border-slate-200">
                  类型: {selectedEdge.relationTypeCode}
                </span>
              ) : null}
              {selectedEdge.isTransitive ? (
                <span className="rounded-full bg-emerald-50 px-2 py-1 text-[10px] text-emerald-700 border border-emerald-200">
                  传递
                </span>
              ) : null}
              {selectedEdge.isSymmetric ? (
                <span className="rounded-full bg-amber-50 px-2 py-1 text-[10px] text-amber-700 border border-amber-200">
                  对称
                </span>
              ) : null}
            </div>
          </section>

          <InspectorSection
            title="关系定义"
            description="定义关系的业务语义，影响展示名称、分类和类型编码。"
          >
            <div className="space-y-1.5">
              <label className={INSPECTOR_LABEL_CLASS_NAME}>关系名称 (Label)</label>
              <Input
                value={selectedEdge.label || ''}
                onChange={(e) => updateSelectedEdge({ label: e.target.value })}
                placeholder="例如: CREATED_BY"
                className="h-8 text-[13px] bg-white border-slate-200 focus-visible:bg-white"
              />
            </div>

            <div className="space-y-1.5">
              <label className={INSPECTOR_LABEL_CLASS_NAME}>关系分类</label>
              <Select
                value={selectedEdge.relationCategoryId || 'none'}
                onValueChange={(value) => updateSelectedEdge({ relationCategoryId: !value || value === 'none' ? undefined : value })}
              >
                <SelectTrigger className={COMPACT_SELECT_CLASS_NAME}>
                  <SelectValue placeholder="选择关系分类">
                    {selectedEdge.relationCategoryId
                      ? relationCategories.find((cat) => cat.id === selectedEdge.relationCategoryId)?.name_cn || '选择关系分类'
                      : '无分类'}
                  </SelectValue>
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="none" className="text-[11px]">无分类</SelectItem>
                  {relationCategories.map((cat) => (
                    <SelectItem key={cat.id} value={cat.id} className="text-[11px]">
                      {cat.name_cn}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <div className="space-y-1.5">
              <label className={INSPECTOR_LABEL_CLASS_NAME}>关系类型编码</label>
              <Select
                value={selectedEdge.relationTypeCode || 'auto'}
                onValueChange={(value) =>
                  updateSelectedEdge({ relationTypeCode: !value || value === 'auto' ? undefined : value })
                }
              >
                <SelectTrigger className={COMPACT_SELECT_CLASS_NAME}>
                  <SelectValue placeholder="选择关系类型">
                    {selectedRelationType
                      ? `${selectedRelationType.name_cn} (${selectedRelationType.code})`
                      : '保存时自动生成'}
                  </SelectValue>
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="auto" className="text-[11px]">
                    保存时自动生成
                  </SelectItem>
                  {relationTypeOptions.map((item) => (
                    <SelectItem key={item.id} value={item.code} className="text-[11px]">
                      {item.name_cn} ({item.code})
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              <p className={INSPECTOR_HINT_CLASS_NAME}>固定前缀为 `REL_TYPE_`，不再手工填写完整编码。</p>
            </div>

            <div className="space-y-1.5">
              <label className={INSPECTOR_LABEL_CLASS_NAME}>关系描述</label>
              <Input
                value={selectedEdge.description || ''}
                onChange={(e) => updateSelectedEdge({ description: e.target.value || undefined })}
                placeholder="输入关系说明..."
                className={COMPACT_INPUT_CLASS_NAME}
              />
            </div>
          </InspectorSection>

          <InspectorSection
            title="映射规则"
            description="明确关系从哪个实体字段出发、落到哪个实体字段，以及关系的约束特性。"
          >
            <div className="rounded-xl border border-slate-200 bg-white p-3.5 space-y-3">
              <div className="flex items-center justify-between gap-3">
                <div>
                  <div className="text-[10px] font-semibold uppercase tracking-[0.14em] text-slate-400">映射路径</div>
                  <div className="mt-1 text-[12px] font-semibold text-slate-700">选择源端和目标端用于建立关系的属性</div>
                </div>
                <span className="rounded-full border border-slate-200 bg-slate-50 px-2.5 py-1 text-[10px] font-semibold text-slate-600">
                  {selectedEdge.cardinality || 'N:N'}
                </span>
              </div>

              <RelationEndpointCard
                role="源端"
                nodeLabel={sourceNodeName}
                propertyLabel={sourcePropertyName}
                propertyValue={sourcePropValue}
                propertyOptions={sourcePropertyOptions}
                tone="blue"
                onPropertyChange={(value) =>
                  updateSelectedEdge({ sourcePropCode: !value || value === 'none' ? undefined : value })
                }
              />

              <div className="flex items-center gap-2 px-1">
                <div className="h-px flex-1 bg-slate-200" />
                <div className="flex h-7 w-7 items-center justify-center rounded-full border border-slate-200 bg-slate-50 text-slate-400">
                  <ArrowRight className="h-3.5 w-3.5" />
                </div>
                <div className="h-px flex-1 bg-slate-200" />
              </div>

              <RelationEndpointCard
                role="目标端"
                nodeLabel={targetNodeName}
                propertyLabel={targetPropertyName}
                propertyValue={targetPropValue}
                propertyOptions={targetPropertyOptions}
                tone="emerald"
                onPropertyChange={(value) =>
                  updateSelectedEdge({ targetPropCode: !value || value === 'none' ? undefined : value })
                }
              />

              <div className="rounded-lg border border-blue-100 bg-blue-50/70 px-3 py-2.5">
                <div className="text-[10px] font-semibold uppercase tracking-[0.14em] text-blue-500">当前映射</div>
                <div className="mt-1 break-all font-mono text-[11px] leading-5 text-slate-700">
                  {sourceNodeName}.{sourcePropertyName} → {targetNodeName}.{targetPropertyName}
                </div>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-2">
              <div className="rounded-lg border border-slate-200 bg-white p-3 space-y-2">
                <div className="flex items-center justify-between gap-2">
                  <label className={INSPECTOR_LABEL_CLASS_NAME}>基数约束</label>
                  <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[10px] text-slate-500">
                    {selectedEdge.cardinality || 'N:N'}
                  </span>
                </div>
                <div className="grid grid-cols-2 gap-1.5">
                  {['1:1', '1:N', 'N:1', 'N:N'].map((value) => (
                    <button
                      key={value}
                      type="button"
                      onClick={() => updateSelectedEdge({ cardinality: value })}
                      className={`rounded-md border px-2 py-1.5 text-[11px] font-medium transition-colors ${
                        (selectedEdge.cardinality || 'N:N') === value
                          ? 'border-blue-200 bg-blue-50 text-blue-700'
                          : 'border-slate-200 bg-slate-50 text-slate-600 hover:border-slate-300 hover:bg-slate-100'
                      }`}
                    >
                      {value}
                    </button>
                  ))}
                </div>
              </div>

              <div className="rounded-lg border border-slate-200 bg-white p-3 space-y-2">
                <div className="space-y-0.5">
                  <div className={INSPECTOR_LABEL_CLASS_NAME}>关系特性</div>
                  <p className="text-[10px] leading-4 text-slate-400">用于约束关系语义，而不是控制连线样式。</p>
                </div>
                <div className="flex flex-col gap-1.5">
                  <button
                    type="button"
                    onClick={() => updateSelectedEdge({ isTransitive: !selectedEdge.isTransitive })}
                    className={`flex items-center justify-between rounded-md border px-2.5 py-2 text-[11px] transition-colors ${
                      selectedEdge.isTransitive
                        ? 'border-emerald-200 bg-emerald-50 text-emerald-700'
                        : 'border-slate-200 bg-slate-50 text-slate-600 hover:border-slate-300'
                    }`}
                  >
                    <span>传递关系</span>
                    <span>{selectedEdge.isTransitive ? '开启' : '关闭'}</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => updateSelectedEdge({ isSymmetric: !selectedEdge.isSymmetric })}
                    className={`flex items-center justify-between rounded-md border px-2.5 py-2 text-[11px] transition-colors ${
                      selectedEdge.isSymmetric
                        ? 'border-amber-200 bg-amber-50 text-amber-700'
                        : 'border-slate-200 bg-slate-50 text-slate-600 hover:border-slate-300'
                    }`}
                  >
                    <span>对称关系</span>
                    <span>{selectedEdge.isSymmetric ? '开启' : '关闭'}</span>
                  </button>
                </div>
              </div>
            </div>
          </InspectorSection>

          <InspectorSection
            title="过滤与关联"
            description="先定义源端过滤、再定义目标端过滤，最后决定两端如何关联。"
          >
            {renderEdgeJsonEditor(
              'sourceFilterContent',
              '源筛选条件',
              '{"sourceTable":"po_item_t","sourceColumn":"po_no"}',
              '填写 JSON 对象，描述关系源端的筛选条件。',
            )}
            {renderEdgeJsonEditor(
              'targetFilterContent',
              '目标筛选条件',
              '{"targetTable":"supplier_t","targetColumn":"supplier_id"}',
              '填写 JSON 对象，描述关系目标端的筛选条件。',
            )}
            {renderEdgeJsonEditor(
              'joinConditionContent',
              '关联条件',
              '{"operator":"=","sourceField":"po_no","targetField":"order_no"}',
              '填写 JSON 对象，描述源与目标之间的关联规则。',
            )}
          </InspectorSection>

          <InspectorSection
            title="标签与附加属性"
            description="补充关系检索标签，以及不属于源实体或目标实体本身的关系级信息。"
          >
            <div className="space-y-2">
              <label className={INSPECTOR_LABEL_CLASS_NAME}>关系标签</label>
              <div className="flex gap-2">
                <Input
                  value={edgeTagInput}
                  onChange={(e) => setEdgeTagInput(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' || e.key === ',') {
                      e.preventDefault();
                      addEdgeTag();
                    }
                  }}
                  placeholder="输入标签后回车"
                  className={COMPACT_INPUT_CLASS_NAME}
                />
                <Button size="sm" className="h-8 text-[12px]" onClick={addEdgeTag}>
                  添加
                </Button>
              </div>
              <div className="flex flex-wrap gap-1.5 rounded-lg border border-slate-200 bg-white p-2.5">
                {edgeTagIds.length === 0 ? (
                  <span className="text-[11px] text-slate-400">暂无关系标签</span>
                ) : (
                  edgeTagIds.map((tagId) => (
                    <button
                      key={tagId}
                      onClick={() => removeEdgeTag(tagId)}
                      className="text-[10px] px-2 py-0.5 rounded-full border bg-slate-50 border-slate-200 text-slate-600 hover:border-red-300 hover:text-red-600 transition-colors"
                      title="点击删除标签"
                    >
                      <Tag className="w-2.5 h-2.5 inline mr-0.5" />
                      {tagId}
                    </button>
                  ))
                )}
              </div>
            </div>

            {renderEdgeJsonEditor(
              'relationAttributes',
              '关系附加属性',
              '{"joinType":"LEFT","confidence":0.9}',
              '填写 JSON 对象，留空表示无附加属性。',
            )}
          </InspectorSection>

          <div className="pt-2">
            <Button
              variant="outline"
              size="sm"
              className="w-full text-red-600 border-red-100 hover:bg-red-50 hover:text-red-700 h-8 text-[12px]"
              onClick={() => deleteEdge(selectedEdge.id)}
            >
              <Trash2 className="w-3.5 h-3.5 mr-1.5" /> 删除此关系
            </Button>
          </div>
        </div>
      </aside>
    );
  }

  if (!selectedNode) {
    return (
      <aside className="w-72 border-l bg-slate-50/50 p-4 flex flex-col h-full items-center justify-center text-center text-slate-400 z-20 shrink-0">
        <Database className="w-8 h-8 mb-3 opacity-20" />
        <p className="text-[12px] font-medium">请在画布中选中实体节点</p>
      </aside>
    );
  }

  if (selectedNode.type === 'property') {
    const propertyRef = resolvePropertyRef(selectedNode.id);
    const parentNode = propertyRef ? nodes.find((node) => node.id === propertyRef.parentId) : null;
    const currentProp = parentNode && propertyRef ? parentNode.properties?.[propertyRef.propIndex] : null;
    const currentPropertyTypeOptions = getPropertyTypeOptions(currentProp?.categoryId, currentProp?.propTypeCode);
    const selectedPropertyType = currentPropertyTypeOptions.find((item) => item.code === currentProp?.propTypeCode);
    const parentNodeName = parentNode?.label.replace(/\*/g, '') || '未识别所属实体';
    const currentDataTypeLabel = getPropertyTypeLabel(currentProp?.type);
    const currentCategoryName = currentProp?.categoryId
      ? propertyCategories.find((cat) => cat.id === currentProp.categoryId)?.name_cn || '未设置分类'
      : '未设置分类';
    const currentSourceField = currentProp?.sourceMetadataColumnName || '未映射字段';
    const selectedTagIds = currentProp?.tagIds || [];
    const selectedTagCount = selectedTagIds.length;

    const updateCurrentProperty = (updates: Partial<{
      name: string;
      type: string;
      categoryId?: string;
      tagIds?: string[];
      description?: string;
      propTypeCode?: string;
      sourceMetadataColumnName?: string;
      constraints?: Record<string, unknown>;
    }>) => {
      if (!parentNode || !propertyRef || !parentNode.properties) return;
      const nextProps = [...parentNode.properties];
      const targetProp = nextProps[propertyRef.propIndex];
      if (!targetProp) return;

      const nextProp = { ...targetProp, ...updates };
      nextProps[propertyRef.propIndex] = nextProp;
      updateNodeData(parentNode.id, { properties: nextProps });

      // 同步更新当前属性子节点展示，避免用户需要收起再展开
      updateNodeData(selectedNode.id, {
        label: nextProp.name,
        valueType: nextProp.type,
      });
    };

    const toggleCurrentPropertyTag = (tagId: string) => {
      if (!currentProp) return;
      const currentTagIds = currentProp.tagIds || [];
      if (currentTagIds.includes(tagId)) {
        updateCurrentProperty({ tagIds: currentTagIds.filter((id) => id !== tagId) });
      } else {
        updateCurrentProperty({ tagIds: [...currentTagIds, tagId] });
      }
    };

    const currentPropertyDraftKey = currentProp?.id || selectedNode.id;
    const handleCurrentPropertyConstraintsBlur = (rawValue: string, target: HTMLTextAreaElement) => {
      const parsed = parseJsonObject(rawValue);
      if (parsed.error) {
        setPropertyJsonErrors((current) => ({ ...current, [currentPropertyDraftKey]: parsed.error }));
        return;
      }

      updateCurrentProperty({ constraints: parsed.value });
      setPropertyJsonErrors((current) => ({ ...current, [currentPropertyDraftKey]: null }));
      target.value = formatJsonObject(parsed.value);
    };

    return (
      <aside className="w-72 border-l bg-white flex flex-col h-full overflow-hidden z-20 shrink-0">
        <div className="px-4 py-3 border-b border-slate-100 flex items-center justify-between shrink-0 bg-slate-50/50">
          <div className="flex items-center">
            <Database className="w-3.5 h-3.5 text-slate-400 mr-2" />
            <span className="text-[11px] font-bold text-slate-500 uppercase tracking-wider">属性检查器</span>
          </div>
          <Button
            variant="ghost"
            size="icon"
            className="h-6 w-6 text-slate-400 hover:bg-slate-200 hover:text-slate-700"
            onClick={() => setIsMetadataManagerOpen(true)}
            title="维护属性分类和标签"
          >
            <Settings className="w-3.5 h-3.5" />
          </Button>
        </div>

        <div className="p-4 flex-1 space-y-4 overflow-y-auto">
          {renderMetadataLoadNotice()}
          {!currentProp ? (
            <div className="text-[11px] text-red-500 bg-red-50 border border-red-100 rounded-md p-2">
              未找到该属性对应的父节点数据
            </div>
          ) : (
            <>
              <section className="rounded-xl border border-emerald-100 bg-gradient-to-br from-slate-50 to-teal-50/70 p-3.5">
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <div className="text-[10px] font-semibold uppercase tracking-[0.16em] text-slate-400">属性摘要</div>
                    <div className="mt-1 break-words text-[14px] font-semibold text-slate-800">
                      {currentProp.name || '未命名字段'}
                    </div>
                    <div className="mt-1 text-[11px] text-slate-500">
                      所属实体: <span className="font-medium text-slate-700">{parentNodeName}</span>
                    </div>
                  </div>
                  <span className="rounded-full border border-emerald-200 bg-white px-2.5 py-1 text-[10px] font-semibold text-emerald-700">
                    {currentDataTypeLabel}
                  </span>
                </div>

                <div className="mt-3 grid grid-cols-2 gap-2">
                  <div className="rounded-lg border border-slate-200 bg-white px-3 py-2">
                    <div className="text-[10px] uppercase tracking-[0.14em] text-slate-400">属性分类</div>
                    <div className="mt-1 break-words text-[12px] font-semibold text-slate-700">{currentCategoryName}</div>
                  </div>
                  <div className="rounded-lg border border-slate-200 bg-white px-3 py-2">
                    <div className="text-[10px] uppercase tracking-[0.14em] text-slate-400">源字段</div>
                    <div className="mt-1 break-all font-mono text-[11px] font-medium text-slate-700">{currentSourceField}</div>
                  </div>
                </div>

                <div className="mt-3 flex flex-wrap gap-1.5">
                  <span className="rounded-full border border-slate-200 bg-white px-2 py-1 text-[10px] text-slate-600">
                    类型编码: {selectedPropertyType?.code || '自动推断'}
                  </span>
                  <span className="rounded-full border border-slate-200 bg-white px-2 py-1 text-[10px] text-slate-600">
                    标签数: {selectedTagCount}
                  </span>
                  {currentProp.constraints ? (
                    <span className="rounded-full border border-blue-200 bg-blue-50 px-2 py-1 text-[10px] text-blue-700">
                      已配置约束
                    </span>
                  ) : null}
                </div>
              </section>

              <InspectorSection
                title="基本信息"
                description="维护字段名称与业务说明，让属性含义在画布和导出结果里都更清晰。"
              >
                <div className="space-y-1.5">
                  <label className={INSPECTOR_LABEL_CLASS_NAME}>字段名称</label>
                  <Input
                    value={currentProp.name || ''}
                    onChange={(e) => updateCurrentProperty({ name: e.target.value })}
                    className={COMPACT_INPUT_CLASS_NAME}
                  />
                </div>

                <div className="space-y-1.5">
                  <label className={INSPECTOR_LABEL_CLASS_NAME}>字段描述</label>
                  <textarea
                    value={currentProp.description || ''}
                    onChange={(e) => updateCurrentProperty({ description: e.target.value || undefined })}
                    placeholder="输入字段说明、业务语义或取值约束背景..."
                    className={`${TEXTAREA_CLASS_NAME} min-h-[78px]`}
                  />
                </div>
              </InspectorSection>

              <InspectorSection
                title="类型与映射"
                description="先确定业务上的属性类型，再补充属性编码与源字段映射。"
              >
                <div className="grid grid-cols-2 gap-2">
                  <div className="space-y-1.5">
                    <label className={INSPECTOR_LABEL_CLASS_NAME}>数据类型</label>
                    <Select value={currentProp.type} onValueChange={(value) => value && updateCurrentProperty({ type: value })}>
                      <SelectTrigger className={COMPACT_SELECT_CLASS_NAME}>
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        {PROPERTY_TYPE_OPTIONS.map((option) => (
                          <SelectItem key={option.value} value={option.value} className="text-[11px]">
                            {option.label}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>

                  <div className="space-y-1.5">
                    <label className={INSPECTOR_LABEL_CLASS_NAME}>属性分类</label>
                    <Select
                      value={currentProp.categoryId || 'none'}
                      onValueChange={(value) => updateCurrentProperty({ categoryId: !value || value === 'none' ? undefined : value })}
                    >
                      <SelectTrigger className={COMPACT_SELECT_CLASS_NAME}>
                        <SelectValue placeholder="选择分类">
                          {currentProp.categoryId
                            ? propertyCategories.find((cat) => cat.id === currentProp.categoryId)?.name_cn || '选择分类'
                            : '无分类'}
                        </SelectValue>
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="none" className="text-[11px]">无分类</SelectItem>
                        {propertyCategories.map((cat) => (
                          <SelectItem key={cat.id} value={cat.id} className="text-[11px]">
                            {cat.name_cn}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                </div>

                <div className="space-y-1.5">
                  <label className={INSPECTOR_LABEL_CLASS_NAME}>属性类型编码</label>
                  <Select
                    value={currentProp.propTypeCode || 'auto'}
                    onValueChange={(value) =>
                      updateCurrentProperty({ propTypeCode: !value || value === 'auto' ? undefined : value })
                    }
                  >
                    <SelectTrigger className={COMPACT_SELECT_CLASS_NAME}>
                      <SelectValue placeholder="选择属性类型">
                        {selectedPropertyType
                          ? `${selectedPropertyType.name_cn} (${selectedPropertyType.code})`
                          : '按数据类型自动推断'}
                      </SelectValue>
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="auto" className="text-[11px]">按数据类型自动推断</SelectItem>
                      {currentPropertyTypeOptions.map((item) => (
                        <SelectItem key={item.id} value={item.code} className="text-[11px]">
                          {item.name_cn} ({item.code})
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  <p className={INSPECTOR_HINT_CLASS_NAME}>固定前缀为 `PROP_TYPE_`，通过目录选择或交给系统推断。</p>
                </div>

                <div className="space-y-1.5">
                  <label className={INSPECTOR_LABEL_CLASS_NAME}>源字段名</label>
                  <Input
                    value={currentProp.sourceMetadataColumnName || ''}
                    onChange={(e) => updateCurrentProperty({ sourceMetadataColumnName: e.target.value || undefined })}
                    className={COMPACT_INPUT_CLASS_NAME}
                    placeholder="例如: po_no"
                  />
                </div>
              </InspectorSection>

              <InspectorSection
                title="约束定义"
                description="保持 JSON 扩展能力，同时把约束编辑区单独收口，避免和基础字段混在一起。"
              >
                <div className="rounded-lg border border-slate-200 bg-white p-3 space-y-1.5">
                  <textarea
                    key={`prop-constraints-${selectedNode.id}-${formatJsonObject(currentProp.constraints)}`}
                    defaultValue={formatJsonObject(currentProp.constraints)}
                    onBlur={(e) => handleCurrentPropertyConstraintsBlur(e.target.value, e.target)}
                    placeholder='例如: {"required":true,"maxLength":64}'
                    className={`${TEXTAREA_CLASS_NAME} min-h-[112px]`}
                  />
                  {propertyJsonErrors[currentPropertyDraftKey] ? (
                    <p className="text-[10px] text-red-500">{propertyJsonErrors[currentPropertyDraftKey]}</p>
                  ) : (
                    <p className={INSPECTOR_HINT_CLASS_NAME}>填写 JSON 对象，留空表示无约束。</p>
                  )}
                </div>
              </InspectorSection>

              <InspectorSection
                title="业务标签"
                description="为属性补充检索标签和业务语义标签，便于发布后的查找和治理。"
              >
                <div className="flex items-center justify-between gap-2 rounded-lg border border-slate-200 bg-white px-3 py-2">
                  <div className="text-[11px] text-slate-500">已选择标签</div>
                  <div className="rounded-full bg-slate-100 px-2 py-0.5 text-[10px] font-medium text-slate-600">
                    {selectedTagCount}
                  </div>
                </div>

                <div className="flex flex-wrap gap-2 rounded-lg border border-slate-200 bg-white p-2.5">
                  {businessTags.length === 0 ? (
                    <span className="text-[11px] text-slate-400">无可用标签</span>
                  ) : (
                    businessTags.map((tag) => {
                      const isSelected = currentProp.tagIds?.includes(tag.id);
                      return (
                        <button
                          key={tag.id}
                          onClick={() => toggleCurrentPropertyTag(tag.id)}
                          className={`inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1.5 text-[11px] transition-colors ${
                            isSelected
                              ? 'border-blue-200 bg-blue-50 text-blue-700 shadow-sm'
                              : 'border-slate-200 bg-slate-50 text-slate-600 hover:border-slate-300 hover:bg-slate-100'
                          }`}
                        >
                          <Tag className="h-3 w-3" />
                          <span>{tag.name_cn}</span>
                        </button>
                      );
                    })
                  )}
                </div>
              </InspectorSection>
            </>
          )}
        </div>

        {isMetadataManagerOpen && (
          <PropertyMetadataManagerModal
            propertyCategories={propertyCategories}
            businessTags={businessTags}
            onClose={() => setIsMetadataManagerOpen(false)}
            onMetadataUpdated={(nextCategories, nextTags) => {
              setPropertyCategories(nextCategories);
              setBusinessTags(nextTags);
            }}
          />
        )}
      </aside>
    );
  }

  const handleLabelChange = (e: ChangeEvent<HTMLInputElement>) => {
    const text = e.target.value;
    updateNodeData(selectedNode.id, { label: text });
  };

  const handleDescriptionChange = (e: ChangeEvent<HTMLInputElement>) => {
    updateNodeData(selectedNode.id, { description: e.target.value });
  };

  const addProperty = () => {
    const newProps = [{ id: generatePropId(), name: '新字段', type: 'string', categoryId: undefined, tagIds: [] }, ...(selectedNode.properties || [])];
    updateNodeData(selectedNode.id, { properties: newProps, isExpanded: false });
  };

  const removeProperty = (index: number) => {
    const newProps = [...(selectedNode.properties || [])];
    newProps.splice(index, 1);
    updateNodeData(selectedNode.id, { properties: newProps, isExpanded: false });
  };

  const updateProperty = (
    index: number,
    key: 'name' | 'type' | 'categoryId' | 'tagIds' | 'description' | 'propTypeCode' | 'sourceMetadataColumnName',
    value: string | string[] | null | undefined,
  ) => {
    if (value === null) return;
    updatePropertyData(selectedNode.id, index, { [key]: value } as Partial<PropertyData>);
  };

  const togglePropertyTag = (propIndex: number, tagId: string) => {
    const newProps = [...(selectedNode.properties || [])];
    const prop = newProps[propIndex];
    const currentTags = prop.tagIds || [];

    if (currentTags.includes(tagId)) {
      prop.tagIds = currentTags.filter((id) => id !== tagId);
    } else {
      prop.tagIds = [...currentTags, tagId];
    }

    updateNodeData(selectedNode.id, { properties: newProps, isExpanded: false });
  };

  const handlePropertyConstraintsBlur = (
    propertyPanelId: string,
    propIndex: number,
    rawValue: string,
    target: HTMLTextAreaElement,
  ) => {
    const parsed = parseJsonObject(rawValue);
    if (parsed.error) {
      setPropertyJsonErrors((current) => ({ ...current, [propertyPanelId]: parsed.error }));
      return;
    }

    updatePropertyData(selectedNode.id, propIndex, { constraints: parsed.value });
    setPropertyJsonErrors((current) => ({ ...current, [propertyPanelId]: null }));
    target.value = formatJsonObject(parsed.value);
  };

  const handleDeleteNode = () => {
    if (confirm('确认删除此节点及其所有连线和属性吗？')) {
      deleteNode(selectedNode.id);
    }
  };

  const getPropertyPanelId = (propId: string | undefined, index: number) => propId || `${selectedNode.id}-prop-panel-${index}`;
  const selectedNodeExpandedProperties = expandedPropertiesByNode[selectedNode.id] || {};

  const togglePropertyExpanded = (propertyPanelId: string) => {
    setExpandedPropertiesByNode((current) => ({
      ...current,
      [selectedNode.id]: {
        ...(current[selectedNode.id] || {}),
        [propertyPanelId]: !(current[selectedNode.id] || {})[propertyPanelId],
      },
    }));
  };

  const handleTypeChange = (newType: string | null) => {
    if (!newType) return;
    const selectedCategory = categories.find((c) => c.id === newType);
    if (selectedCategory) {
      updateNodeData(selectedNode.id, {
        type: newType,
        color: selectedCategory.visColor,
      });
    }
  };

  const cleanLabel = selectedNode.label;
  const propertyCount = selectedNode.properties?.length || 0;
  const domainOptions = getDomainOptions(selectedNode.domainCode);
  const selectedDomain = domainOptions.find((item) => item.code === selectedNode.domainCode);

  return (
    <aside className="w-72 border-l bg-white flex flex-col h-full overflow-hidden shadow-sm z-20 shrink-0">
      <div className="px-4 py-3 border-b border-slate-100 flex items-center justify-between shrink-0 bg-slate-50/50">
        <div className="flex items-center">
          <Database className="w-3.5 h-3.5 text-blue-500 mr-2" />
          <span className="text-[11px] font-bold text-slate-500 uppercase tracking-wider">节点检查器</span>
        </div>
        <div className="flex items-center gap-2">
          <Select value={selectedNode.type} onValueChange={handleTypeChange}>
            <SelectTrigger className="h-6 px-2 text-[10px] font-bold uppercase border-transparent hover:border-slate-200 bg-white shadow-sm min-w-[70px]">
              <SelectValue>
                {(() => {
                  const cat = categories.find((c) => c.id === selectedNode.type);
                  if (cat) {
                    return (
                      <div className="flex items-center gap-1.5">
                        <div className={`w-2 h-2 rounded-full border ${cat.colorClass.split(' ')[0]} ${cat.colorClass.split(' ')[1]}`} />
                        {cat.name}
                      </div>
                    );
                  }
                  return selectedNode.type;
                })()}
              </SelectValue>
            </SelectTrigger>
            <SelectContent className="z-[60]">
              {categories.map((cat) => (
                <SelectItem key={cat.id} value={cat.id} className="text-[11px] cursor-pointer">
                  <div className="flex items-center gap-1.5">
                    <div className={`w-2 h-2 rounded-full border ${cat.colorClass.split(' ')[0]} ${cat.colorClass.split(' ')[1]}`} />
                    {cat.name}
                  </div>
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
          <button onClick={handleDeleteNode} className="p-1 hover:bg-red-50 hover:text-red-500 text-slate-400 rounded transition-colors" title="删除节点">
            <Trash className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>

      <div className="p-4 overflow-y-auto flex-1 flex flex-col gap-5">
        {renderMetadataLoadNotice()}
        <div className="space-y-4">
          <div className="space-y-1.5">
            <label className="text-[12px] font-semibold text-slate-700">实体名称</label>
            <Input value={cleanLabel} onChange={handleLabelChange} className="h-8 text-[13px] bg-slate-50/50 focus-visible:bg-white" />
          </div>

          <div className="space-y-1.5">
            <label className="text-[12px] font-semibold text-slate-700">业务描述</label>
            <Input
              value={selectedNode.description || ''}
              onChange={handleDescriptionChange}
              placeholder="输入描述..."
              className="h-8 text-[13px] bg-slate-50/50 focus-visible:bg-white"
            />
          </div>

          <div className="space-y-1.5">
            <label className="text-[12px] font-semibold text-slate-700">业务域编码</label>
            <Select
              value={selectedNode.domainCode || 'default'}
              onValueChange={(value) =>
                updateNodeData(selectedNode.id, { domainCode: !value || value === 'default' ? undefined : value })
              }
            >
              <SelectTrigger className="h-8 text-[12px] bg-slate-50/50 border-slate-200">
                <SelectValue placeholder="选择业务域">
                  {selectedDomain ? `${selectedDomain.name_cn} (${selectedDomain.code})` : '默认业务域'}
                </SelectValue>
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="default" className="text-[11px]">默认业务域</SelectItem>
                {domainOptions.map((item) => (
                  <SelectItem key={item.id} value={item.code} className="text-[11px]">
                    {item.name_cn} ({item.code})
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            <p className="text-[10px] text-slate-400">固定前缀为 `DOM_`，请选择已有业务域。</p>
          </div>

          <div className="space-y-1.5">
            <label className="text-[12px] font-semibold text-slate-700">源表名</label>
            <Input
              value={selectedNode.sourceMetadataTableName || ''}
              onChange={(e) => updateNodeData(selectedNode.id, { sourceMetadataTableName: e.target.value || undefined })}
              placeholder="例如: po_header_t"
              className="h-8 text-[12px] bg-slate-50/50 focus-visible:bg-white"
            />
          </div>
        </div>

        <div className="border-t border-slate-100 pt-4">
          <div className="flex justify-between items-center mb-3">
            <div className="flex flex-col">
              <div className="flex items-center gap-2">
                <label className="text-[12px] font-semibold text-slate-700">属性定义</label>
                <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[10px] font-medium text-slate-500">
                  {propertyCount}
                </span>
              </div>
              <span className="text-[10px] text-slate-400">在画布点击以查看可视化节点</span>
            </div>
            <div className="flex items-center gap-1">
              <Button
                variant="ghost"
                size="icon"
                className="h-6 w-6 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
                onClick={() => setIsMetadataManagerOpen(true)}
                title="维护属性分类和标签"
              >
                <Settings className="w-3.5 h-3.5" />
              </Button>
              <Button variant="ghost" size="sm" onClick={addProperty} className="h-6 px-2 text-[11px] text-blue-600 hover:bg-blue-50 hover:text-blue-700">
                <Plus className="w-3 h-3 mr-1" /> 新增
              </Button>
            </div>
          </div>

          <div className="rounded-xl border border-slate-200 bg-white overflow-hidden">
            {!selectedNode.properties || selectedNode.properties.length === 0 ? (
              <p className="text-[11px] text-slate-400 text-center py-5 bg-slate-50/50">暂无属性数据</p>
            ) : (
              selectedNode.properties.map((prop, idx) => {
                const propertyPanelId = getPropertyPanelId(prop.id, idx);
                const isExpanded = selectedNodeExpandedProperties[propertyPanelId] === true;
                const isCollapsed = !isExpanded;
                const propertyTypeOptions = getPropertyTypeOptions(prop.categoryId, prop.propTypeCode);
                const selectedPropertyType = propertyTypeOptions.find((item) => item.code === prop.propTypeCode);
                const propertyCategoryName = prop.categoryId
                  ? propertyCategories.find((c) => c.id === prop.categoryId)?.name_cn || '无分类'
                  : '无分类';
                const propertyTypeLabel = getPropertyTypeLabel(prop.type);
                const propertyTagNames = (prop.tagIds || [])
                  .map((tagId) => businessTags.find((tag) => tag.id === tagId)?.name_cn)
                  .filter((tagName): tagName is string => Boolean(tagName));
                const propertyTagSummary = propertyTagNames.length > 0
                  ? `${propertyTagNames.slice(0, 2).join('、')}${propertyTagNames.length > 2 ? ` 等 ${propertyTagNames.length} 个` : ''}`
                  : '无标签';

                return (
                  <div
                    key={propertyPanelId}
                    className={`${idx > 0 ? 'border-t border-slate-200' : ''} group transition-colors`}
                  >
                    <div className={`flex items-start gap-2 px-3 py-3 ${isExpanded ? 'bg-slate-50/80' : 'bg-white hover:bg-slate-50/70'}`}>
                      <button
                        type="button"
                        className="min-w-0 flex-1 text-left"
                        onClick={() => togglePropertyExpanded(propertyPanelId)}
                        title={isCollapsed ? '展开属性' : '收起属性'}
                      >
                        <div className="flex items-start gap-2">
                          <span className="mt-[2px] shrink-0 text-slate-400 transition-transform duration-200">
                            {isCollapsed ? <ChevronRight className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
                          </span>
                          <p className="min-w-0 flex-1 break-words text-[12px] font-semibold leading-5 text-slate-800">
                            {prop.name || '未命名字段'}
                          </p>
                        </div>
                        <div className="mt-1.5 space-y-1 text-[10px] leading-4">
                          <div className="flex items-start gap-2">
                            <span className="w-8 shrink-0 text-slate-400">类型</span>
                            <span className="min-w-0 break-words text-slate-600">{propertyTypeLabel}</span>
                          </div>
                          <div className="flex items-start gap-2">
                            <span className="w-8 shrink-0 text-slate-400">分类</span>
                            <span className="min-w-0 break-words text-slate-600">{propertyCategoryName}</span>
                          </div>
                          <div className="flex items-start gap-2">
                            <span className="w-8 shrink-0 text-slate-400">标签</span>
                            <span className="min-w-0 break-words text-slate-600">{propertyTagSummary}</span>
                          </div>
                        </div>
                      </button>
                      <Button
                        variant="ghost"
                        size="icon"
                        className="mt-0.5 h-7 w-7 shrink-0 rounded-lg text-slate-300 opacity-0 transition-all group-hover:opacity-100 hover:bg-red-50 hover:text-red-500 focus-visible:opacity-100"
                        title="删除属性"
                        onClick={() => removeProperty(idx)}
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </Button>
                    </div>

                    {!isCollapsed && (
                      <div className="border-t border-slate-200 bg-slate-50/70 px-3 py-3">
                        <div className="space-y-3">
                          <div className="space-y-1.5">
                            <label className="text-[10px] font-medium text-slate-500">字段名称</label>
                            <Input
                              value={prop.name}
                              onChange={(e) => updateProperty(idx, 'name', e.target.value)}
                              className="h-9 w-full bg-white text-[12px]"
                              placeholder="字段名"
                            />
                          </div>

                          <div className="space-y-1.5">
                            <label className="text-[10px] font-medium text-slate-500">数据类型</label>
                            <Select value={prop.type} onValueChange={(value) => value && updateProperty(idx, 'type', value)}>
                              <SelectTrigger className="h-9 w-full bg-white text-[11px]">
                                <SelectValue />
                              </SelectTrigger>
                              <SelectContent>
                                {PROPERTY_TYPE_OPTIONS.map((option) => (
                                  <SelectItem key={option.value} value={option.value} className="text-[11px]">
                                    {option.label}
                                  </SelectItem>
                                ))}
                              </SelectContent>
                            </Select>
                          </div>

                          <div className="space-y-1.5">
                            <label className="text-[10px] font-medium text-slate-500">属性分类</label>
                            <Select
                              value={prop.categoryId || 'none'}
                              onValueChange={(value) => updateProperty(idx, 'categoryId', !value || value === 'none' ? undefined : value)}
                            >
                              <SelectTrigger className="h-9 w-full bg-white text-[10px]">
                                <SelectValue placeholder="选择分类">
                                  {prop.categoryId ? propertyCategories.find((c) => c.id === prop.categoryId)?.name_cn || '选择分类' : '无分类'}
                                </SelectValue>
                              </SelectTrigger>
                              <SelectContent>
                                <SelectItem value="none" className="text-[10px]">无分类</SelectItem>
                                {propertyCategories.map((cat) => (
                                  <SelectItem key={cat.id} value={cat.id} className="text-[10px]">
                                    {cat.name_cn}
                                  </SelectItem>
                                ))}
                              </SelectContent>
                            </Select>
                          </div>

                          <div className="space-y-1.5">
                            <label className="text-[10px] font-medium text-slate-500">属性类型编码</label>
                            <Select
                              value={prop.propTypeCode || 'auto'}
                              onValueChange={(value) => updateProperty(idx, 'propTypeCode', !value || value === 'auto' ? undefined : value)}
                            >
                              <SelectTrigger className="h-9 w-full bg-white text-[11px]">
                                <SelectValue placeholder="选择属性类型">
                                  {selectedPropertyType
                                    ? `${selectedPropertyType.name_cn} (${selectedPropertyType.code})`
                                    : '按数据类型自动推断'}
                                </SelectValue>
                              </SelectTrigger>
                              <SelectContent>
                                <SelectItem value="auto" className="text-[10px]">按数据类型自动推断</SelectItem>
                                {propertyTypeOptions.map((item) => (
                                  <SelectItem key={item.id} value={item.code} className="text-[10px]">
                                    {item.name_cn} ({item.code})
                                  </SelectItem>
                                ))}
                              </SelectContent>
                            </Select>
                            <p className="text-[10px] text-slate-400">固定前缀为 `PROP_TYPE_`。</p>
                          </div>

                          <div className="space-y-1.5">
                            <label className="text-[10px] font-medium text-slate-500">源字段名</label>
                            <Input
                              value={prop.sourceMetadataColumnName || ''}
                              onChange={(e) => updateProperty(idx, 'sourceMetadataColumnName', e.target.value || undefined)}
                              className="h-9 w-full bg-white text-[12px]"
                              placeholder="例如: po_no"
                            />
                          </div>

                          <div className="space-y-1.5">
                            <label className="text-[10px] font-medium text-slate-500">字段描述</label>
                            <Input
                              value={prop.description || ''}
                              onChange={(e) => updateProperty(idx, 'description', e.target.value || undefined)}
                              className="h-9 w-full bg-white text-[12px]"
                              placeholder="输入字段说明..."
                            />
                          </div>

                          <div className="space-y-1.5">
                            <label className="text-[10px] font-medium text-slate-500">约束条件</label>
                            <textarea
                              key={`constraints-${propertyPanelId}-${formatJsonObject(prop.constraints)}`}
                              defaultValue={formatJsonObject(prop.constraints)}
                              onBlur={(e) => handlePropertyConstraintsBlur(propertyPanelId, idx, e.target.value, e.target)}
                              placeholder='例如: {"required":true,"precision":18}'
                              className={TEXTAREA_CLASS_NAME}
                            />
                            {propertyJsonErrors[propertyPanelId] ? (
                              <p className="text-[10px] text-red-500">{propertyJsonErrors[propertyPanelId]}</p>
                            ) : (
                              <p className="text-[10px] text-slate-400">填写 JSON 对象，留空表示无约束。</p>
                            )}
                          </div>

                          <div className="space-y-1.5">
                            <label className="text-[10px] font-medium text-slate-500">业务标签</label>
                            <div className="flex flex-wrap gap-1.5 rounded-lg border border-slate-200 bg-white p-2">
                              {businessTags.length === 0 ? (
                                <span className="text-[10px] text-slate-400">无可用标签</span>
                              ) : (
                                businessTags.map((tag) => {
                                  const isSelected = prop.tagIds?.includes(tag.id);
                                  return (
                                    <button
                                      key={tag.id}
                                      onClick={() => togglePropertyTag(idx, tag.id)}
                                      className={`text-[10px] px-2 py-0.5 rounded-full border transition-colors ${
                                        isSelected
                                          ? 'bg-blue-100 border-blue-400 text-blue-700'
                                          : 'bg-slate-50 border-slate-200 text-slate-600 hover:border-slate-300'
                                      }`}
                                    >
                                      <Tag className="w-2.5 h-2.5 inline mr-0.5" />
                                      {tag.name_cn}
                                    </button>
                                  );
                                })
                              )}
                            </div>
                          </div>
                        </div>
                      </div>
                    )}
                  </div>
                );
              })
            )}
          </div>
        </div>
      </div>

      {isMetadataManagerOpen && (
        <PropertyMetadataManagerModal
          propertyCategories={propertyCategories}
          businessTags={businessTags}
          onClose={() => setIsMetadataManagerOpen(false)}
          onMetadataUpdated={(nextCategories, nextTags) => {
            setPropertyCategories(nextCategories);
            setBusinessTags(nextTags);
          }}
        />
      )}
    </aside>
  );
}
