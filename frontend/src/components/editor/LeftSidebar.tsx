import { DragEvent, useState, useMemo, useEffect } from 'react';
import { useEditorStore } from '@/store/editorStore';
import { Plus, GripVertical, FileText, Users, Hash, Zap, ChevronDown, ChevronRight, Edit3, Trash2, Settings, Search } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { TemplateEditorModal } from './TemplateEditorModal';
import { CategoryManagerModal } from './CategoryManagerModal';

type BackendEntityCategory = {
  id: string;
  name: string;
  color?: string;
};

type BackendEntityTemplate = {
  id: string;
  category_id: string;
  name_cn: string;
  description?: string;
  metadata_col?: {
    colorClass?: string;
    visColor?: {
      background: string;
      border: string;
      highlight: { background: string; border: string };
    };
  };
};

export function LeftSidebar() {
  const templates = useEditorStore((state) => state.templates);
  const setTemplates = useEditorStore((state) => state.setTemplates);
  const categories = useEditorStore((state) => state.categories);
  const setCategories = useEditorStore((state) => state.setCategories);
  const addTemplate = useEditorStore((state) => state.addTemplate);
  const deleteTemplate = useEditorStore((state) => state.deleteTemplate);

  const handleDeleteTemplate = async (templateId: string) => {
    // 乐观更新：立刻在前端删除
    deleteTemplate(templateId);

    // 同步删除后端
    try {
      await fetch(`http://127.0.0.1:8000/api/v1/editor/templates/entities/${templateId}`, {
        method: 'DELETE'
      });
    } catch (e) {
      console.error('Failed to delete template from backend:', e);
    }
  };

  // 组件挂载时从后端加载实体分类和模板
  useEffect(() => {
    const loadData = async () => {
      try {
        // 1. 先加载实体分类
        const categoriesResponse = await fetch('http://127.0.0.1:8000/api/v1/editor/categories/entities');
        let loadedCategories = categories; // 默认使用当前的 categories

        if (categoriesResponse.ok) {
          const categoriesData: BackendEntityCategory[] = await categoriesResponse.json();
          if (categoriesData && categoriesData.length > 0) {
            // 将后端分类转换为前端格式
            const parsedCategories = categoriesData.map((cat) => {
              // 根据颜色生成 Tailwind colorClass 和 vis-network visColor
              const colorMap: Record<string, { colorClass: string; visColor: { background: string; border: string; highlight: { background: string; border: string } } }> = {
                '#4472C4': {
                  colorClass: 'bg-blue-100 border-blue-500 text-blue-900',
                  visColor: { background: '#dbeafe', border: '#3b82f6', highlight: { background: '#bfdbfe', border: '#2563eb' } }
                },
                '#70AD47': {
                  colorClass: 'bg-emerald-100 border-emerald-500 text-emerald-900',
                  visColor: { background: '#d1fae5', border: '#10b981', highlight: { background: '#a7f3d0', border: '#059669' } }
                },
                '#ED7D31': {
                  colorClass: 'bg-orange-100 border-orange-500 text-orange-900',
                  visColor: { background: '#ffedd5', border: '#f97316', highlight: { background: '#fed7aa', border: '#ea580c' } }
                },
                '#A5A5A5': {
                  colorClass: 'bg-gray-100 border-gray-500 text-gray-900',
                  visColor: { background: '#f3f4f6', border: '#6b7280', highlight: { background: '#e5e7eb', border: '#4b5563' } }
                },
                '#7030A0': {
                  colorClass: 'bg-purple-100 border-purple-500 text-purple-900',
                  visColor: { background: '#f3e8ff', border: '#a855f7', highlight: { background: '#e9d5ff', border: '#9333ea' } }
                },
                '#00B0F0': {
                  colorClass: 'bg-cyan-100 border-cyan-500 text-cyan-900',
                  visColor: { background: '#cffafe', border: '#06b6d4', highlight: { background: '#a5f3fc', border: '#0891b2' } }
                },
              };

              const colorConfig = colorMap[cat.color] || colorMap['#A5A5A5'];

              return {
                id: cat.id,
                name: cat.name,
                colorClass: colorConfig.colorClass,
                visColor: colorConfig.visColor
              };
            });
            setCategories(parsedCategories);
            loadedCategories = parsedCategories; // 使用新加载的 categories
          }
        }

        // 2. 再加载实体模板（使用刚加载的 categories）
        const templatesResponse = await fetch('http://127.0.0.1:8000/api/v1/editor/templates/entities');
        if (templatesResponse.ok) {
          const templatesData: BackendEntityTemplate[] = await templatesResponse.json();
          if (templatesData && templatesData.length > 0) {
            // 将后端的模板格式转换为前端 store 需要的格式
            const parsedTemplates = templatesData.map((t) => {
              const matchedCat = loadedCategories.find(c => c.id === t.category_id);
              return {
                id: t.id,
                type: t.category_id,
                label: t.name_cn,
                description: t.description || '',
                colorClass: t.metadata_col?.colorClass || matchedCat?.colorClass || 'bg-gray-100 border-gray-500 text-gray-900',
                visColor: t.metadata_col?.visColor || matchedCat?.visColor || { background: '#f3f4f6', border: '#6b7280', highlight: { background: '#e5e7eb', border: '#4b5563' } }
              };
            });
            setTemplates(parsedTemplates);
          }
        }
      } catch (err) {
        console.error('Failed to load data from backend', err);
      }
    };
    loadData();
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  
  const [expandedGroups, setExpandedGroups] = useState<Record<string, boolean>>({
    document: true,
    participant: true,
    concept: true,
    event: true
  });
  
  const [editingTemplateId, setEditingTemplateId] = useState<string | null>(null);
  const [isEditingNew, setIsEditingNew] = useState<boolean>(false);
  const [isCategoryManagerOpen, setIsCategoryManagerOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');

  const toggleGroup = (type: string) => {
    setExpandedGroups(prev => ({
      ...prev,
      [type]: !prev[type]
    }));
  };

  const onDragStart = (event: DragEvent<HTMLDivElement>, nodeType: string, label: string, templateId: string) => {
    event.dataTransfer.setData('application/reactflow', nodeType);
    event.dataTransfer.setData('application/reactflow-label', label);
    event.dataTransfer.setData('application/reactflow-templateId', templateId);
    event.dataTransfer.effectAllowed = 'copy';
  };

  const getIconForType = (type: string) => {
    switch (type) {
      case 'document': return <FileText className="w-4 h-4" />;
      case 'participant': return <Users className="w-4 h-4" />;
      case 'concept': return <Hash className="w-4 h-4" />;
      case 'event': return <Zap className="w-4 h-4" />;
      default: return <FileText className="w-4 h-4" />;
    }
  };

  const handleAddTemplate = () => {
    const randomSuffix = Math.random().toString(36).substr(2, 9);
    const newId = `tpl-new-${randomSuffix}`;
    // 获取第一个有效的实体分类
    const defaultCat = categories.length > 0 ? categories[0] : null;
    const catId = defaultCat ? defaultCat.id : 'concept';
    const catColorClass = defaultCat ? defaultCat.colorClass : 'bg-amber-100 border-amber-500 text-amber-900';
    const catVisColor = defaultCat ? defaultCat.visColor : { background: '#fef3c7', border: '#f59e0b', highlight: { background: '#fde68a', border: '#d97706' } };

    addTemplate({
      id: newId,
      type: catId,
      label: '新实体',
      description: '',
      colorClass: catColorClass,
      visColor: catVisColor
    });
    
    setIsEditingNew(true);
    setEditingTemplateId(newId);
  };

  // Filter templates based on search query
  const filteredTemplates = useMemo(() => {
    if (!searchQuery.trim()) return templates;
    const lowerQuery = searchQuery.toLowerCase();
    return templates.filter(t => 
      t.label.toLowerCase().includes(lowerQuery) || 
      (t.description && t.description.toLowerCase().includes(lowerQuery))
    );
  }, [templates, searchQuery]);

  return (
    <>
      <aside className="w-64 border-r bg-white flex flex-col h-full overflow-hidden shadow-sm z-20 shrink-0">
        {/* 侧边栏头部 */}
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

        {/* 模糊搜索框 */}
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

        {/* 侧边栏内容区 - 列表展示 */}
        <div className="flex-1 overflow-y-auto p-3 space-y-4">
          {filteredTemplates.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-10 text-slate-400">
              <Search className="w-8 h-8 mb-2 opacity-20" />
              <p className="text-[11px] font-medium">无匹配模板</p>
            </div>
          ) : (
            categories.map(group => {
              const groupTemplates = filteredTemplates.filter(t => t.type === group.id);
              if (groupTemplates.length === 0) return null;
              
              const isExpanded = expandedGroups[group.id] !== false; // 默认为展开

              // 从 colorClass 中提取文字颜色
              const textColorMatch = group.colorClass.match(/text-([a-z]+)-/);
              const colorName = textColorMatch ? textColorMatch[1] : 'slate';

              return (
                <div key={group.id} className="space-y-1">
                  {/* 分组标题，可折叠 */}
                  <button 
                    onClick={() => toggleGroup(group.id)}
                    className="w-full flex items-center justify-between px-2 py-1.5 text-[12px] font-semibold text-slate-700 hover:bg-slate-50 rounded group transition-colors"
                  >
                    <div className="flex items-center gap-2">
                      <span className={`text-${colorName}-600`}>{getIconForType(group.id)}</span>
                      {group.name}
                      <span className="text-[10px] bg-slate-100 text-slate-500 px-1.5 rounded-full font-medium ml-1">
                        {groupTemplates.length}
                      </span>
                    </div>
                    {isExpanded ? 
                      <ChevronDown className="w-3.5 h-3.5 text-slate-400 group-hover:text-slate-600" /> : 
                      <ChevronRight className="w-3.5 h-3.5 text-slate-400 group-hover:text-slate-600" />
                    }
                  </button>

                  {/* 分组下的模板列表 */}
                  {isExpanded && (
                    <div className="space-y-1.5 pt-1 pl-1">
                      {groupTemplates.map((template) => (
                        <div
                          key={template.id}
                          draggable
                          onDragStart={(e) => onDragStart(e, template.type, template.label.split(' ')[0], template.id)}
                          className={`
                            group flex flex-col p-2.5 rounded-lg border cursor-grab active:cursor-grabbing
                            hover:shadow-md transition-all duration-200 bg-white
                            ${template.colorClass.replace('bg-', 'hover:bg-').replace('100', '50/50')}
                          `}
                        >
                          <div className="flex items-center justify-between mb-1">
                            <div className="flex items-center gap-2">
                              <GripVertical className="w-3.5 h-3.5 text-slate-300 opacity-0 group-hover:opacity-100 transition-opacity" />
                              <span className="text-[12px] font-bold text-slate-700 leading-none">
                                {template.label}
                              </span>
                            </div>
                            {/* 操作图标，悬浮显示 */}
                            <div className="flex items-center opacity-0 group-hover:opacity-100 transition-opacity">
                              <button 
                                className="p-1 hover:bg-slate-100 rounded text-slate-400" 
                                title="编辑模板"
                                onClick={(e) => { 
                                  e.stopPropagation(); 
                                  setIsEditingNew(false);
                                  setEditingTemplateId(template.id); 
                                }}
                              >
                                <Edit3 className="w-3 h-3" />
                              </button>
                              <button
                                className="p-1 hover:bg-red-50 rounded text-red-400 hover:text-red-500"
                                title="删除模板"
                                onClick={(e) => { e.stopPropagation(); handleDeleteTemplate(template.id); }}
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
      
      {/* 模板编辑弹窗 */}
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

      {/* 分类管理弹窗 */}
      {isCategoryManagerOpen && (
        <CategoryManagerModal onClose={() => setIsCategoryManagerOpen(false)} />
      )}
    </>
  );
}
