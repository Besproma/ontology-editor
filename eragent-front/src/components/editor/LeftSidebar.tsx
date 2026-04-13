import { useEffect, useMemo, useState, type DragEvent } from 'react';
import { Plus, GripVertical, FileText, Users, Hash, Zap, ChevronDown, ChevronRight, Edit3, Trash2, Settings, Search } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { deleteEntityTemplate, fetchEntityCategories, fetchEntityTemplates, type EntityTemplate } from '@/lib/api';
import {
  DEFAULT_CATEGORY_THEME,
  mapEntityCategoryToStore,
  resolveCategoryHoverClass,
} from '@/lib/editor-category-theme';
import { isVisColor } from '@/lib/editor-node-color';
import { useEditorStore } from '@/store/editorStore';
import { CategoryManagerModal } from './CategoryManagerModal';
import { TemplateEditorModal } from './TemplateEditorModal';

const DEFAULT_TEMPLATE_COLOR_CLASS = `${DEFAULT_CATEGORY_THEME.bgClass} ${DEFAULT_CATEGORY_THEME.borderClass} ${DEFAULT_CATEGORY_THEME.textClass}`;

const toStoreTemplate = (
  template: EntityTemplate,
  loadedCategories: ReturnType<typeof useEditorStore.getState>['categories'],
) => {
  const matchedCategory = loadedCategories.find((category) => category.id === template.category_id);

  return {
    id: template.id,
    code: template.code,
    type: template.category_id,
    label: template.name_cn,
    description: template.description || '',
    colorClass: template.metadata_col?.colorClass || matchedCategory?.colorClass || DEFAULT_TEMPLATE_COLOR_CLASS,
    visColor: isVisColor(template.metadata_col?.visColor)
      ? template.metadata_col.visColor
      : matchedCategory?.visColor || DEFAULT_CATEGORY_THEME.visColor,
  };
};

export function LeftSidebar() {
  const templates = useEditorStore((state) => state.templates);
  const setTemplates = useEditorStore((state) => state.setTemplates);
  const categories = useEditorStore((state) => state.categories);
  const setCategories = useEditorStore((state) => state.setCategories);
  const addTemplate = useEditorStore((state) => state.addTemplate);
  const deleteTemplate = useEditorStore((state) => state.deleteTemplate);

  const [expandedGroups, setExpandedGroups] = useState<Record<string, boolean>>({
    document: true,
    participant: true,
    concept: true,
    event: true,
  });
  const [editingTemplateId, setEditingTemplateId] = useState<string | null>(null);
  const [isEditingNew, setIsEditingNew] = useState(false);
  const [isCategoryManagerOpen, setIsCategoryManagerOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');

  useEffect(() => {
    const loadData = async () => {
      try {
        const [categoryData, templateData] = await Promise.all([
          fetchEntityCategories(),
          fetchEntityTemplates(),
        ]);

        const loadedCategories = categoryData.length > 0
          ? categoryData.map(mapEntityCategoryToStore)
          : categories;
        if (categoryData.length > 0) {
          setCategories(loadedCategories);
        }

        if (templateData.length > 0) {
          setTemplates(templateData.map((template) => toStoreTemplate(template, loadedCategories)));
        }
      } catch (err) {
        console.error('Failed to load data from backend', err);
      }
    };

    void loadData();
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleDeleteTemplate = async (templateId: string) => {
    try {
      await deleteEntityTemplate(templateId);
      deleteTemplate(templateId);
    } catch (error) {
      console.error('Failed to delete template from backend:', error);
      alert('删除模板失败，请稍后重试。');
    }
  };

  const toggleGroup = (type: string) => {
    setExpandedGroups((prev) => ({
      ...prev,
      [type]: !prev[type],
    }));
  };

  const onDragStart = (
    event: DragEvent<HTMLDivElement>,
    nodeType: string,
    label: string,
    templateId: string,
  ) => {
    event.dataTransfer.setData('application/reactflow', nodeType);
    event.dataTransfer.setData('application/reactflow-label', label);
    event.dataTransfer.setData('application/reactflow-templateId', templateId);
    event.dataTransfer.effectAllowed = 'copy';
  };

  const getIconForType = (type: string) => {
    switch (type) {
      case 'document':
        return <FileText className="w-4 h-4" />;
      case 'participant':
        return <Users className="w-4 h-4" />;
      case 'concept':
        return <Hash className="w-4 h-4" />;
      case 'event':
        return <Zap className="w-4 h-4" />;
      default:
        return <FileText className="w-4 h-4" />;
    }
  };

  const handleAddTemplate = () => {
    const randomSuffix = Math.random().toString(36).slice(2, 11);
    const newId = `tpl-new-${randomSuffix}`;
    const defaultCategory = categories[0];

    addTemplate({
      id: newId,
      type: defaultCategory?.id || 'concept',
      label: '新实体',
      description: '',
      colorClass: defaultCategory?.colorClass || DEFAULT_TEMPLATE_COLOR_CLASS,
      visColor: defaultCategory?.visColor || DEFAULT_CATEGORY_THEME.visColor,
    });

    setIsEditingNew(true);
    setEditingTemplateId(newId);
  };

  const filteredTemplates = useMemo(() => {
    if (!searchQuery.trim()) {
      return templates;
    }
    const lowerQuery = searchQuery.toLowerCase();
    return templates.filter((template) =>
      template.label.toLowerCase().includes(lowerQuery) ||
      (template.description && template.description.toLowerCase().includes(lowerQuery)),
    );
  }, [searchQuery, templates]);

  return (
    <>
      <aside className="w-64 border-r bg-white flex flex-col h-full overflow-hidden shadow-sm z-20 shrink-0">
        <div className="px-4 py-3 border-b border-slate-100 flex items-center justify-between shrink-0 bg-slate-50/50">
          <h2 className="text-[11px] font-bold text-slate-500 uppercase tracking-wider flex items-center">
            <div className="w-1.5 h-1.5 rounded-full bg-blue-500 mr-2" />
            实体模板库
          </h2>
          <div className="flex gap-1">
            <Button
              variant="ghost"
              size="icon"
              className="h-6 w-6 text-slate-400 hover:bg-slate-200 hover:text-slate-600"
              onClick={() => setIsCategoryManagerOpen(true)}
              title="管理实体类型"
            >
              <Settings className="w-3.5 h-3.5" />
            </Button>
            <Button
              variant="ghost"
              size="icon"
              className="h-6 w-6 text-blue-600 hover:bg-blue-50 hover:text-blue-700"
              onClick={handleAddTemplate}
              title="新建模板"
            >
              <Plus className="w-3.5 h-3.5" />
            </Button>
          </div>
        </div>

        <div className="px-3 pt-3 pb-1 shrink-0 bg-white">
          <div className="relative">
            <Search className="absolute left-2.5 top-1/2 -translate-y-1/2 w-3.5 h-3.5 text-slate-400" />
            <Input
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="搜索模板..."
              className="h-8 pl-8 text-[12px] bg-slate-50 border-transparent focus-visible:bg-white focus-visible:ring-1 focus-visible:ring-blue-500 rounded-md"
            />
          </div>
        </div>

        <div className="flex-1 overflow-y-auto p-3 space-y-4">
          {filteredTemplates.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-10 text-slate-400">
              <Search className="w-8 h-8 mb-2 opacity-20" />
              <p className="text-[11px] font-medium">无匹配模板</p>
            </div>
          ) : (
            categories.map((group) => {
              const groupTemplates = filteredTemplates.filter((template) => template.type === group.id);
              if (groupTemplates.length === 0) {
                return null;
              }

              const isExpanded = expandedGroups[group.id] !== false;
              const hoverClass = resolveCategoryHoverClass(group);

              return (
                <div key={group.id} className="space-y-1">
                  <button
                    onClick={() => toggleGroup(group.id)}
                    className="w-full flex items-center justify-between px-2 py-1.5 text-[12px] font-semibold text-slate-700 hover:bg-slate-50 rounded group transition-colors"
                  >
                    <div className="flex items-center gap-2">
                      <span style={{ color: group.visColor.border }}>{getIconForType(group.id)}</span>
                      {group.name}
                      <span className="text-[10px] bg-slate-100 text-slate-500 px-1.5 rounded-full font-medium ml-1">
                        {groupTemplates.length}
                      </span>
                    </div>
                    {isExpanded ? (
                      <ChevronDown className="w-3.5 h-3.5 text-slate-400 group-hover:text-slate-600" />
                    ) : (
                      <ChevronRight className="w-3.5 h-3.5 text-slate-400 group-hover:text-slate-600" />
                    )}
                  </button>

                  {isExpanded && (
                    <div className="space-y-1.5 pt-1 pl-1">
                      {groupTemplates.map((template) => (
                        <div
                          key={template.id}
                          draggable
                          onDragStart={(event) =>
                            onDragStart(event, template.type, template.label.split(' ')[0], template.id)
                          }
                          className={`
                            group flex flex-col p-2.5 rounded-lg border cursor-grab active:cursor-grabbing
                            hover:shadow-md transition-all duration-200 bg-white
                            ${hoverClass}
                          `}
                        >
                          <div className="flex items-center justify-between mb-1">
                            <div className="flex items-center gap-2">
                              <GripVertical className="w-3.5 h-3.5 text-slate-300 opacity-0 group-hover:opacity-100 transition-opacity" />
                              <span className="text-[12px] font-bold text-slate-700 leading-none">
                                {template.label}
                              </span>
                            </div>
                            <div className="flex items-center opacity-0 group-hover:opacity-100 transition-opacity">
                              <button
                                className="p-1 hover:bg-slate-100 rounded text-slate-400"
                                title="编辑模板"
                                onClick={(event) => {
                                  event.stopPropagation();
                                  setIsEditingNew(false);
                                  setEditingTemplateId(template.id);
                                }}
                              >
                                <Edit3 className="w-3 h-3" />
                              </button>
                              <button
                                className="p-1 hover:bg-red-50 rounded text-red-400 hover:text-red-500"
                                title="删除模板"
                                onClick={(event) => {
                                  event.stopPropagation();
                                  void handleDeleteTemplate(template.id);
                                }}
                              >
                                <Trash2 className="w-3 h-3" />
                              </button>
                            </div>
                          </div>
                          <p className="text-[10px] text-slate-500 leading-relaxed pl-5 line-clamp-2">
                            {template.description}
                          </p>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              );
            })
          )}
        </div>
      </aside>

      {editingTemplateId && (
        <TemplateEditorModal
          templateId={editingTemplateId}
          isNew={isEditingNew}
          onClose={() => {
            setEditingTemplateId(null);
            setIsEditingNew(false);
          }}
        />
      )}

      {isCategoryManagerOpen && (
        <CategoryManagerModal onClose={() => setIsCategoryManagerOpen(false)} />
      )}
    </>
  );
}
