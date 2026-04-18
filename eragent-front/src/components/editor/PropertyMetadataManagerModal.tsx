import { useEffect, useMemo, useState } from 'react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { X, Plus, Save, Trash2 } from 'lucide-react';
import type { BusinessTag, PropertyCategory } from '@/store/editorStore';
import {
  deleteBusinessTag,
  deletePropertyCategory,
  fetchBusinessTags,
  fetchPropertyCategories,
  upsertBusinessTag,
  upsertPropertyCategory,
} from '@/lib/api';

interface PropertyMetadataManagerModalProps {
  propertyCategories: PropertyCategory[];
  businessTags: BusinessTag[];
  onClose: () => void;
  onMetadataUpdated: (categories: PropertyCategory[], tags: BusinessTag[]) => void;
}

const normalizeCode = (prefix: string, value: string) => {
  const sanitized = value
    .trim()
    .toUpperCase()
    .replace(/[^A-Z0-9]+/g, '_')
    .replace(/^_+|_+$/g, '');
  if (!sanitized) {
    return `${prefix}_${Math.random().toString(36).substring(2, 8).toUpperCase()}`;
  }
  return `${prefix}_${sanitized}`;
};

export function PropertyMetadataManagerModal({
  propertyCategories,
  businessTags,
  onClose,
  onMetadataUpdated,
}: PropertyMetadataManagerModalProps) {
  const [newCategoryName, setNewCategoryName] = useState('');
  const [newTagName, setNewTagName] = useState('');
  const [categoryDrafts, setCategoryDrafts] = useState<Record<string, string>>({});
  const [tagDrafts, setTagDrafts] = useState<Record<string, string>>({});
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    const nextCategoryDrafts: Record<string, string> = {};
    propertyCategories.forEach((cat) => {
      nextCategoryDrafts[cat.id] = cat.name_cn;
    });
    setCategoryDrafts(nextCategoryDrafts);
  }, [propertyCategories]);

  useEffect(() => {
    const nextTagDrafts: Record<string, string> = {};
    businessTags.forEach((tag) => {
      nextTagDrafts[tag.id] = tag.name_cn;
    });
    setTagDrafts(nextTagDrafts);
  }, [businessTags]);

  const canAddCategory = useMemo(() => newCategoryName.trim().length > 0, [newCategoryName]);
  const canAddTag = useMemo(() => newTagName.trim().length > 0, [newTagName]);

  const reloadMetadata = async () => {
    const [categories, tags] = await Promise.all([fetchPropertyCategories(), fetchBusinessTags()]);
    onMetadataUpdated(categories, tags);
  };

  const handleAddCategory = async () => {
    if (!canAddCategory) return;
    const name = newCategoryName.trim();
    setSaving(true);
    try {
      await upsertPropertyCategory({
        code: normalizeCode('PROP_CAT', name),
        name_cn: name,
        sort_order: propertyCategories.length,
        is_active: true,
      });
      setNewCategoryName('');
      await reloadMetadata();
    } finally {
      setSaving(false);
    }
  };

  const handleSaveCategory = async (category: PropertyCategory) => {
    const name = (categoryDrafts[category.id] || '').trim();
    if (!name) return;
    setSaving(true);
    try {
      await upsertPropertyCategory({
        id: category.id,
        code: category.code || normalizeCode('PROP_CAT', name),
        name_cn: name,
        color: category.color,
        sort_order: category.sort_order,
        is_active: category.is_active,
      });
      await reloadMetadata();
    } finally {
      setSaving(false);
    }
  };

  const handleDeleteCategory = async (categoryId: string) => {
    if (!confirm('确认删除该属性分类吗？')) return;
    setSaving(true);
    try {
      await deletePropertyCategory(categoryId);
      await reloadMetadata();
    } finally {
      setSaving(false);
    }
  };

  const handleAddTag = async () => {
    if (!canAddTag) return;
    const name = newTagName.trim();
    setSaving(true);
    try {
      await upsertBusinessTag({
        code: normalizeCode('TAG', name),
        name_cn: name,
        is_active: true,
      });
      setNewTagName('');
      await reloadMetadata();
    } finally {
      setSaving(false);
    }
  };

  const handleSaveTag = async (tag: BusinessTag) => {
    const name = (tagDrafts[tag.id] || '').trim();
    if (!name) return;
    setSaving(true);
    try {
      await upsertBusinessTag({
        id: tag.id,
        code: tag.code || normalizeCode('TAG', name),
        name_cn: name,
        color: tag.color,
        icon: tag.icon,
        description: tag.description,
        is_active: tag.is_active,
      });
      await reloadMetadata();
    } finally {
      setSaving(false);
    }
  };

  const handleDeleteTag = async (tagId: string) => {
    if (!confirm('确认删除该业务标签吗？')) return;
    setSaving(true);
    try {
      await deleteBusinessTag(tagId);
      await reloadMetadata();
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/30 backdrop-blur-sm">
      <div className="flex max-h-[88vh] w-[760px] flex-col overflow-hidden rounded-xl bg-white shadow-xl">
        <div className="flex items-center justify-between border-b bg-slate-50 px-4 py-3 shrink-0">
          <h3 className="text-[13px] font-semibold text-slate-800">属性分类与标签维护</h3>
          <button onClick={onClose} className="rounded-full p-1 text-slate-500 hover:bg-slate-200" title="关闭">
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="grid grid-cols-2 gap-4 overflow-y-auto p-4">
          <div className="rounded-lg border border-slate-200 bg-white">
            <div className="border-b px-3 py-2 text-[12px] font-semibold text-slate-700">属性分类</div>
            <div className="space-y-2 p-3">
              <div className="flex gap-2">
                <Input
                  value={newCategoryName}
                  onChange={(e) => setNewCategoryName(e.target.value)}
                  placeholder="新增分类名称"
                  className="h-8 text-[12px]"
                />
                <Button size="sm" className="h-8 text-[12px]" disabled={!canAddCategory || saving} onClick={handleAddCategory}>
                  <Plus className="mr-1 h-3.5 w-3.5" />
                  新增
                </Button>
              </div>
              <div className="max-h-[46vh] space-y-2 overflow-y-auto">
                {propertyCategories.map((cat) => (
                  <div key={cat.id} className="flex items-center gap-2 rounded border border-slate-100 p-2">
                    <Input
                      value={categoryDrafts[cat.id] ?? ''}
                      onChange={(e) => setCategoryDrafts((prev) => ({ ...prev, [cat.id]: e.target.value }))}
                      className="h-7 text-[12px]"
                    />
                    <Button
                      variant="ghost"
                      size="icon"
                      className="h-7 w-7 text-slate-500 hover:bg-blue-50 hover:text-blue-600"
                      onClick={() => handleSaveCategory(cat)}
                      disabled={saving}
                      title="保存"
                    >
                      <Save className="h-3.5 w-3.5" />
                    </Button>
                    <Button
                      variant="ghost"
                      size="icon"
                      className="h-7 w-7 text-slate-400 hover:bg-red-50 hover:text-red-500"
                      onClick={() => handleDeleteCategory(cat.id)}
                      disabled={saving}
                      title="删除"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </Button>
                  </div>
                ))}
                {propertyCategories.length === 0 && (
                  <p className="rounded bg-slate-50 py-4 text-center text-[11px] text-slate-400">暂无属性分类</p>
                )}
              </div>
            </div>
          </div>

          <div className="rounded-lg border border-slate-200 bg-white">
            <div className="border-b px-3 py-2 text-[12px] font-semibold text-slate-700">业务标签</div>
            <div className="space-y-2 p-3">
              <div className="flex gap-2">
                <Input
                  value={newTagName}
                  onChange={(e) => setNewTagName(e.target.value)}
                  placeholder="新增标签名称"
                  className="h-8 text-[12px]"
                />
                <Button size="sm" className="h-8 text-[12px]" disabled={!canAddTag || saving} onClick={handleAddTag}>
                  <Plus className="mr-1 h-3.5 w-3.5" />
                  新增
                </Button>
              </div>
              <div className="max-h-[46vh] space-y-2 overflow-y-auto">
                {businessTags.map((tag) => (
                  <div key={tag.id} className="flex items-center gap-2 rounded border border-slate-100 p-2">
                    <Input
                      value={tagDrafts[tag.id] ?? ''}
                      onChange={(e) => setTagDrafts((prev) => ({ ...prev, [tag.id]: e.target.value }))}
                      className="h-7 text-[12px]"
                    />
                    <Button
                      variant="ghost"
                      size="icon"
                      className="h-7 w-7 text-slate-500 hover:bg-blue-50 hover:text-blue-600"
                      onClick={() => handleSaveTag(tag)}
                      disabled={saving}
                      title="保存"
                    >
                      <Save className="h-3.5 w-3.5" />
                    </Button>
                    <Button
                      variant="ghost"
                      size="icon"
                      className="h-7 w-7 text-slate-400 hover:bg-red-50 hover:text-red-500"
                      onClick={() => handleDeleteTag(tag.id)}
                      disabled={saving}
                      title="删除"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </Button>
                  </div>
                ))}
                {businessTags.length === 0 && (
                  <p className="rounded bg-slate-50 py-4 text-center text-[11px] text-slate-400">暂无业务标签</p>
                )}
              </div>
            </div>
          </div>
        </div>

        <div className="flex justify-end border-t bg-slate-50 px-4 py-3 shrink-0">
          <Button size="sm" className="h-8 text-[12px] px-6" onClick={onClose}>
            完成
          </Button>
        </div>
      </div>
    </div>
  );
}
