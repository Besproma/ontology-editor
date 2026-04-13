import { useEditorStore } from '@/store/editorStore';
import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import { Plus, Trash2, Link as LinkIcon, Database, Trash, Tag, Settings, ChevronDown, ChevronRight } from 'lucide-react';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { useEffect, useState, type ChangeEvent } from 'react';
import { fetchPropertyCategories, fetchBusinessTags, fetchRelationCategories } from '@/lib/api';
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

export function RightPanel() {
  const [isMetadataManagerOpen, setIsMetadataManagerOpen] = useState(false);
  const [edgeTagDraft, setEdgeTagDraft] = useState<{ edgeId: string | null; value: string }>({
    edgeId: null,
    value: '',
  });
  const [expandedPropertiesByNode, setExpandedPropertiesByNode] = useState<Record<string, Record<string, boolean>>>({});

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
      try {
        const [categories, tags, relationCats] = await Promise.all([
          fetchPropertyCategories(),
          fetchBusinessTags(),
          fetchRelationCategories(),
        ]);
        setPropertyCategories(categories);
        setBusinessTags(tags);
        setRelationCategories(relationCats);
      } catch (error) {
        console.error('Failed to load property metadata:', error);
      }
    };
    loadMetadata();
  }, [setPropertyCategories, setBusinessTags, setRelationCategories]);

  if (selectedEdgeId) {
    const selectedEdge = edges.find((e) => e.id === selectedEdgeId);
    if (!selectedEdge) return null;

    const sourceNode = nodes.find((n) => n.id === selectedEdge.from);
    const targetNode = nodes.find((n) => n.id === selectedEdge.to);
    const edgeTagIds = selectedEdge.relationTagIds || [];
    const edgeTagInput = edgeTagDraft.edgeId === selectedEdgeId ? edgeTagDraft.value : '';

    const updateSelectedEdge = (updates: Partial<typeof selectedEdge>) => {
      updateEdgeData(selectedEdge.id, updates);
    };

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

    return (
      <aside className="w-72 border-l bg-white flex flex-col h-full overflow-hidden shadow-sm z-20 shrink-0">
        <div className="px-4 py-3 border-b border-slate-100 flex items-center shrink-0 bg-slate-50/50">
          <LinkIcon className="w-3.5 h-3.5 text-blue-500 mr-2" />
          <span className="text-[11px] font-bold text-slate-500 uppercase tracking-wider">关系检查器</span>
        </div>

        <div className="p-4 flex-1 space-y-5 overflow-y-auto">
          <div className="bg-slate-50 p-3 rounded-lg border border-slate-100 text-[12px] text-slate-600 flex flex-col gap-2">
            <div className="flex items-center gap-2">
              <span className="w-10 text-slate-400 font-medium text-right">从 :</span>
              <span className="font-bold text-slate-700 truncate">{sourceNode?.label.replace(/\*/g, '') || 'Unknown'}</span>
            </div>
            <div className="flex items-center gap-2">
              <span className="w-10 text-slate-400 font-medium text-right">连至 :</span>
              <span className="font-bold text-slate-700 truncate">{targetNode?.label.replace(/\*/g, '') || 'Unknown'}</span>
            </div>
          </div>

          <div className="space-y-1.5">
            <label className="text-[12px] font-semibold text-slate-700">关系名称 (Label)</label>
            <Input
              value={selectedEdge.label || ''}
              onChange={(e) => updateSelectedEdge({ label: e.target.value })}
              placeholder="例如: CREATED_BY"
              className="h-8 text-[13px] bg-slate-50/50 focus-visible:bg-white"
            />
          </div>

          <div className="space-y-1.5">
            <label className="text-[12px] font-semibold text-slate-700">关系分类</label>
            <Select
              value={selectedEdge.relationCategoryId || 'none'}
              onValueChange={(value) => updateSelectedEdge({ relationCategoryId: !value || value === 'none' ? undefined : value })}
            >
              <SelectTrigger className="h-8 text-[12px] bg-slate-50/50 border-slate-200">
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

          <div className="space-y-2">
            <label className="text-[12px] font-semibold text-slate-700">关系标签</label>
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
                className="h-8 text-[12px] bg-slate-50/50 focus-visible:bg-white"
              />
              <Button size="sm" className="h-8 text-[12px]" onClick={addEdgeTag}>
                添加
              </Button>
            </div>
            <div className="flex flex-wrap gap-1.5">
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

    const updateCurrentProperty = (updates: Partial<{ name: string; type: string; categoryId?: string; tagIds?: string[] }>) => {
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
          {!currentProp ? (
            <div className="text-[11px] text-red-500 bg-red-50 border border-red-100 rounded-md p-2">
              未找到该属性对应的父节点数据
            </div>
          ) : (
            <>
          <div className="space-y-1.5">
            <label className="text-[12px] font-semibold text-slate-700">字段名称</label>
            <Input
              value={currentProp.name || ''}
              onChange={(e) => updateCurrentProperty({ name: e.target.value })}
              className="h-8 text-[13px] bg-slate-50/50 focus-visible:bg-white"
            />
          </div>
          <div className="space-y-1.5">
            <label className="text-[12px] font-semibold text-slate-700">数据类型</label>
            <Select value={currentProp.type} onValueChange={(value) => value && updateCurrentProperty({ type: value })}>
              <SelectTrigger className="h-8 text-[12px] bg-slate-50/50 border-slate-200">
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
            <label className="text-[12px] font-semibold text-slate-700">属性分类</label>
            <Select
              value={currentProp.categoryId || 'none'}
              onValueChange={(value) => updateCurrentProperty({ categoryId: !value || value === 'none' ? undefined : value })}
            >
              <SelectTrigger className="h-8 text-[12px] bg-slate-50/50 border-slate-200">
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
          <div className="space-y-1.5">
            <label className="text-[12px] font-semibold text-slate-700">业务标签</label>
            <div className="flex flex-wrap gap-1.5">
              {businessTags.length === 0 ? (
                <span className="text-[11px] text-slate-400">无可用标签</span>
              ) : (
                businessTags.map((tag) => {
                  const isSelected = currentProp.tagIds?.includes(tag.id);
                  return (
                    <button
                      key={tag.id}
                      onClick={() => toggleCurrentPropertyTag(tag.id)}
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

  const updateProperty = (index: number, key: 'name' | 'type' | 'categoryId' | 'tagIds', value: string | string[] | null | undefined) => {
    if (value === null) return;
    const newProps = [...(selectedNode.properties || [])];
    newProps[index] = { ...newProps[index], [key]: value };

    // 如果节点当前是展开状态，我们希望实时更新那些小圆圈的名字
    // 为了简单起见，我们直接调用 isExpanded: false 会让圆圈收回，用户再点一次就能看到最新的。
    updateNodeData(selectedNode.id, { properties: newProps, isExpanded: false });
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
                            <Select value={prop.type} onValueChange={(value) => updateProperty(idx, 'type', value)}>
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
                              onValueChange={(value) => updateProperty(idx, 'categoryId', value === 'none' ? undefined : value)}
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
