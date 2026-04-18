import { useState } from 'react';
import { X, Plus, Trash2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { deleteEntityCategory, upsertEntityCategory } from '@/lib/api';
import {
  PRESET_CATEGORY_THEMES,
  buildCategoryColorClass,
  buildEditorCode,
  getCategoryIndicatorClasses,
  getCategoryThemeById,
  mapEntityCategoryToStore,
  resolveCategoryTheme,
} from '@/lib/editor-category-theme';
import { useEditorStore } from '@/store/editorStore';

interface CategoryManagerModalProps {
  onClose: () => void;
}

export function CategoryManagerModal({ onClose }: CategoryManagerModalProps) {
  const categories = useEditorStore((state) => state.categories);
  const addCategory = useEditorStore((state) => state.addCategory);
  const updateCategory = useEditorStore((state) => state.updateCategory);
  const deleteCategory = useEditorStore((state) => state.deleteCategory);

  const [newCatName, setNewCatName] = useState('');
  const [selectedThemeId, setSelectedThemeId] = useState('rose');
  const [draftNames, setDraftNames] = useState<Record<string, string>>(() =>
    Object.fromEntries(categories.map((category) => [category.id, category.name])),
  );

  const handleAdd = async () => {
    const trimmedName = newCatName.trim();
    if (!trimmedName) {
      return;
    }

    const randomSuffix = Math.random().toString(36).substring(2, 6);
    const newId = `cat_${randomSuffix}`;
    const theme = getCategoryThemeById(selectedThemeId);

    try {
      const savedCategory = await upsertEntityCategory({
        id: newId,
        code: buildEditorCode('ETN_CAT', trimmedName, newId),
        name_cn: trimmedName,
        color: theme.color,
      });
      const mappedCategory = mapEntityCategoryToStore(savedCategory);
      addCategory(mappedCategory);
      setDraftNames((current) => ({ ...current, [mappedCategory.id]: mappedCategory.name }));
      setNewCatName('');
    } catch (error) {
      console.error('Failed to create category:', error);
      alert('新增分类失败，请稍后重试。');
    }
  };

  const handleRename = async (categoryId: string) => {
    const category = categories.find((item) => item.id === categoryId);
    if (!category) {
      return;
    }

    const nextName = (draftNames[categoryId] ?? '').trim();
    if (!nextName) {
      setDraftNames((current) => ({ ...current, [categoryId]: category.name }));
      return;
    }

    if (nextName === category.name) {
      return;
    }

    const theme = resolveCategoryTheme(category);
    try {
      const savedCategory = await upsertEntityCategory({
        id: categoryId,
        code: category.code || buildEditorCode('ETN_CAT', nextName, categoryId),
        name_cn: nextName,
        color: category.color || theme.color,
      });
      const mappedCategory = mapEntityCategoryToStore(savedCategory);
      updateCategory(categoryId, mappedCategory);
      setDraftNames((current) => ({ ...current, [categoryId]: mappedCategory.name }));
    } catch (error) {
      console.error('Failed to rename category:', error);
      setDraftNames((current) => ({ ...current, [categoryId]: category.name }));
      alert('分类重命名失败，请稍后重试。');
    }
  };

  const handleDelete = async (categoryId: string) => {
    if (categories.length <= 1) {
      alert('至少需要保留一个实体分类！');
      return;
    }

    if (!confirm('删除该分类后，原属于此分类的模板样式可能会丢失。确定删除吗？')) {
      return;
    }

    try {
      await deleteEntityCategory(categoryId);
      deleteCategory(categoryId);
      setDraftNames((current) => {
        const next = { ...current };
        delete next[categoryId];
        return next;
      });
    } catch (error) {
      console.error('Failed to delete category:', error);
      alert('删除失败：该分类可能仍被模板使用，或后端暂时不可用。');
    }
  };

  return (
    <div className="fixed inset-0 bg-black/30 backdrop-blur-sm z-50 flex items-center justify-center">
      <div className="bg-white rounded-xl shadow-xl w-[500px] flex flex-col overflow-hidden animate-in fade-in zoom-in-95 duration-200 max-h-[85vh]">
        <div className="px-4 py-3 border-b flex items-center justify-between bg-slate-50 shrink-0">
          <h3 className="font-semibold text-slate-800 text-[13px]">实体分类维护</h3>
          <button onClick={onClose} className="p-1 hover:bg-slate-200 rounded-full text-slate-500">
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="p-5 flex-1 overflow-y-auto space-y-6">
          <div className="bg-slate-50 p-4 rounded-lg border border-slate-100 space-y-3">
            <h4 className="text-[12px] font-semibold text-slate-700">添加新分类</h4>
            <div className="flex gap-2">
              <Input
                value={newCatName}
                onChange={(e) => setNewCatName(e.target.value)}
                placeholder="分类名称 (如：组织架构)"
                className="h-8 text-[12px] flex-1 bg-white"
              />
              <Button size="sm" onClick={handleAdd} className="h-8 text-[12px] bg-blue-600">
                <Plus className="w-3.5 h-3.5 mr-1" /> 添加
              </Button>
            </div>

            <div className="space-y-1.5 pt-1">
              <label className="text-[11px] font-medium text-slate-500">选择主题色：</label>
              <div className="flex gap-2 flex-wrap">
                {PRESET_CATEGORY_THEMES.map((theme) => (
                  <button
                    key={theme.id}
                    onClick={() => setSelectedThemeId(theme.id)}
                    className={`w-6 h-6 rounded-full border-2 transition-all ${buildCategoryColorClass(theme)} ${selectedThemeId === theme.id ? 'ring-2 ring-offset-2 ring-blue-500 scale-110' : 'opacity-70 hover:opacity-100'}`}
                    title={theme.id}
                  />
                ))}
              </div>
            </div>
          </div>

          <div className="space-y-3">
            <h4 className="text-[12px] font-semibold text-slate-700 border-b pb-2">现有分类 ({categories.length})</h4>
            <div className="space-y-2">
              {categories.map((category) => (
                <div key={category.id} className="flex items-center justify-between p-2 rounded-md border border-slate-100 bg-white hover:border-slate-300 transition-colors">
                  <div className="flex items-center gap-3">
                    <div className={`w-3 h-3 rounded-full border ${getCategoryIndicatorClasses(category)}`} />
                    <Input
                      value={draftNames[category.id] ?? category.name}
                      onChange={(e) => {
                        const nextName = e.target.value;
                        setDraftNames((current) => ({ ...current, [category.id]: nextName }));
                      }}
                      onBlur={() => void handleRename(category.id)}
                      className="h-7 text-[13px] font-medium text-slate-700 border-transparent hover:border-slate-200 focus-visible:ring-1 focus-visible:bg-white px-2 py-0 bg-transparent w-[200px]"
                    />
                  </div>
                  <button
                    onClick={() => void handleDelete(category.id)}
                    className="p-1.5 text-slate-400 hover:text-red-500 hover:bg-red-50 rounded transition-colors"
                    title="删除分类"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              ))}
            </div>
          </div>
        </div>

        <div className="px-4 py-3 border-t bg-slate-50 flex justify-end shrink-0">
          <Button size="sm" onClick={onClose} className="h-8 text-[12px] px-6">
            完成
          </Button>
        </div>
      </div>
    </div>
  );
}
