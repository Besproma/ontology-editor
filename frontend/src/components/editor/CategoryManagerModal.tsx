import { useState } from 'react';
import { useEditorStore } from '@/store/editorStore';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { X, Plus, Trash2 } from 'lucide-react';

interface CategoryManagerModalProps {
  onClose: () => void;
}

// 预设几种可选的颜色主题
const PRESET_COLOR_THEMES = [
  { id: 'emerald', bg: 'bg-emerald-100', border: 'border-emerald-500', text: 'text-emerald-900', visBg: '#d1fae5', visBorder: '#10b981', hlBg: '#a7f3d0', hlBorder: '#059669' },
  { id: 'blue', bg: 'bg-blue-100', border: 'border-blue-500', text: 'text-blue-900', visBg: '#dbeafe', visBorder: '#3b82f6', hlBg: '#bfdbfe', hlBorder: '#2563eb' },
  { id: 'amber', bg: 'bg-amber-100', border: 'border-amber-500', text: 'text-amber-900', visBg: '#fef3c7', visBorder: '#f59e0b', hlBg: '#fde68a', hlBorder: '#d97706' },
  { id: 'purple', bg: 'bg-purple-100', border: 'border-purple-500', text: 'text-purple-900', visBg: '#f3e8ff', visBorder: '#a855f7', hlBg: '#e9d5ff', hlBorder: '#9333ea' },
  { id: 'rose', bg: 'bg-rose-100', border: 'border-rose-500', text: 'text-rose-900', visBg: '#ffe4e6', visBorder: '#f43f5e', hlBg: '#fecdd3', hlBorder: '#e11d48' },
  { id: 'cyan', bg: 'bg-cyan-100', border: 'border-cyan-500', text: 'text-cyan-900', visBg: '#cffafe', visBorder: '#06b6d4', hlBg: '#a5f3fc', hlBorder: '#0891b2' },
];

export function CategoryManagerModal({ onClose }: CategoryManagerModalProps) {
  const categories = useEditorStore((state) => state.categories);
  const addCategory = useEditorStore((state) => state.addCategory);
  const deleteCategory = useEditorStore((state) => state.deleteCategory);

  const [newCatName, setNewCatName] = useState('');
  const [selectedThemeId, setSelectedThemeId] = useState('rose');

  const handleAdd = () => {
    if (!newCatName.trim()) return;
    
    // 生成纯字母的 ID
    const randomSuffix = Math.random().toString(36).substring(2, 6);
    const newId = `cat_${randomSuffix}`;
    
    const theme = PRESET_COLOR_THEMES.find(t => t.id === selectedThemeId) || PRESET_COLOR_THEMES[0];

    addCategory({
      id: newId,
      name: newCatName.trim(),
      colorClass: `${theme.bg} ${theme.border} ${theme.text}`,
      visColor: {
        background: theme.visBg,
        border: theme.visBorder,
        highlight: { background: theme.hlBg, border: theme.hlBorder }
      }
    });

    setNewCatName('');
  };

  const handleDelete = (id: string) => {
    if (categories.length <= 1) {
      alert("至少需要保留一个实体分类！");
      return;
    }
    if (confirm("删除该分类后，原属于此分类的模板样式可能会丢失。确定删除吗？")) {
      deleteCategory(id);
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
          {/* 新增分类区域 */}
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
                {PRESET_COLOR_THEMES.map(theme => (
                  <button
                    key={theme.id}
                    onClick={() => setSelectedThemeId(theme.id)}
                    className={`w-6 h-6 rounded-full border-2 transition-all ${theme.bg} ${theme.border} ${selectedThemeId === theme.id ? 'ring-2 ring-offset-2 ring-blue-500 scale-110' : 'opacity-70 hover:opacity-100'}`}
                    title={theme.id}
                  />
                ))}
              </div>
            </div>
          </div>

          {/* 现有分类列表 */}
          <div className="space-y-3">
            <h4 className="text-[12px] font-semibold text-slate-700 border-b pb-2">现有分类 ({categories.length})</h4>
            <div className="space-y-2">
              {categories.map((cat) => (
                <div key={cat.id} className="flex items-center justify-between p-2 rounded-md border border-slate-100 bg-white hover:border-slate-300 transition-colors">
                  <div className="flex items-center gap-3">
                    <div className={`w-3 h-3 rounded-full border ${cat.colorClass.split(' ')[0]} ${cat.colorClass.split(' ')[1]}`} />
                    <Input
                      value={cat.name}
                      onChange={(e) => {
                        useEditorStore.getState().updateCategory(cat.id, { name: e.target.value });
                      }}
                      className="h-7 text-[13px] font-medium text-slate-700 border-transparent hover:border-slate-200 focus-visible:ring-1 focus-visible:bg-white px-2 py-0 bg-transparent w-[200px]"
                    />
                  </div>
                  <button
                    onClick={() => handleDelete(cat.id)}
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
