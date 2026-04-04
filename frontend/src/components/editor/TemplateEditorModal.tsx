import { useState } from 'react';
import { NodeTemplate, useEditorStore, EntityNodeType } from '@/store/editorStore';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { X, Box } from 'lucide-react';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';

interface TemplateEditorModalProps {
  templateId: string;
  onClose: () => void;
  isNew?: boolean; // 新增一个标志位，判断是否是新建过程
}

export function TemplateEditorModal({ templateId, onClose, isNew = false }: TemplateEditorModalProps) {
  const { templates, updateTemplate, deleteTemplate, categories } = useEditorStore();
  const template = templates.find(t => t.id === templateId);

  // Initialize state directly from template, removing the need for useEffect
  const [formData, setFormData] = useState<Partial<NodeTemplate>>(
    template ? {
      label: template.label,
      type: template.type,
      description: template.description,
    } : {}
  );

  if (!template) return null;

  const handleSave = async () => {
    let finalUpdate = { ...formData };
    if (formData.type && formData.type !== template.type) {
      const selectedCategory = categories.find(c => c.id === formData.type);
      if (selectedCategory) {
        finalUpdate = {
          ...finalUpdate,
          colorClass: selectedCategory.colorClass,
          visColor: selectedCategory.visColor
        };
      }
    }

    // Optimistic UI update
    updateTemplate(templateId, finalUpdate);

    // Sync to backend
    try {
      const backendPayload = {
        id: templateId,
        code: `TPL_${Date.now()}`,
        name_cn: finalUpdate.label || template.label,
        category_id: finalUpdate.type || template.type,
        description: finalUpdate.description || template.description,
        metadata_json: {
          colorClass: finalUpdate.colorClass || template.colorClass,
          visColor: finalUpdate.visColor || template.visColor
        }
      };

      await fetch('http://127.0.0.1:8000/api/v1/editor/templates/entities', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(backendPayload)
      });
    } catch (e) {
      console.error('Failed to sync template to backend:', e);
    }

    onClose();
  };

  const handleCancel = () => {
    // 如果是新建过程中取消，直接把那个提前生成的临时模板删掉
    if (isNew) {
      deleteTemplate(templateId);
    }
    onClose();
  };

  return (
    <div className="fixed inset-0 bg-slate-900/40 backdrop-blur-sm z-50 flex items-center justify-center p-4">
      <div className="bg-white rounded-xl shadow-2xl w-full max-w-[420px] flex flex-col overflow-hidden animate-in fade-in zoom-in-95 duration-200">
        
        <div className="px-5 py-4 border-b flex items-center justify-between bg-white relative">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-blue-50 border border-blue-100 flex items-center justify-center">
              <Box className="w-4 h-4 text-blue-600" />
            </div>
            <div>
              <h3 className="font-bold text-slate-800 text-[14px] leading-none mb-1">
                {isNew ? '新建实体模板' : '编辑实体模板'}
              </h3>
              <p className="text-[11px] text-slate-400 leading-none">
                配置图谱左侧的预设模板基础信息
              </p>
            </div>
          </div>
          <button 
            onClick={handleCancel} 
            className="p-1.5 hover:bg-slate-100 rounded-lg text-slate-400 hover:text-slate-600 transition-colors absolute top-4 right-4"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
        
        <div className="p-6 space-y-5 bg-slate-50/50">
          <div className="space-y-2">
            <label className="text-[12px] font-bold text-slate-700">模板名称 <span className="text-red-500">*</span></label>
            <Input 
              value={formData.label || ''} 
              onChange={e => setFormData({...formData, label: e.target.value})}
              className="h-9 text-[13px] bg-white border-slate-200 focus-visible:ring-1 focus-visible:ring-blue-500"
              placeholder="例如: 采购订单 (PO)"
              autoFocus
            />
          </div>

          <div className="space-y-2">
            <label className="text-[12px] font-bold text-slate-700">实体分类 <span className="text-red-500">*</span></label>
            <Select
              value={formData.type || template.type}
              onValueChange={(val: EntityNodeType | null) => {
                if (val) setFormData({...formData, type: val});
              }}
            >
              <SelectTrigger className="h-9 text-[13px] bg-white border-slate-200 focus:ring-1 focus:ring-blue-500 shadow-sm">
                <SelectValue placeholder="请选择实体分类">
                  {(() => {
                    const selectedValue = formData.type || template.type;
                    const cat = categories.find(c => c.id === selectedValue);
                    if (cat) {
                      return (
                        <div className="flex items-center gap-2">
                          <div className={`w-2.5 h-2.5 rounded-full border ${cat.colorClass.split(' ')[0]} ${cat.colorClass.split(' ')[1]}`} />
                          {cat.name}
                        </div>
                      );
                    }
                    return null;
                  })()}
                </SelectValue>
              </SelectTrigger>
              <SelectContent className="z-[60]">
                {categories.map(cat => (
                  <SelectItem key={cat.id} value={cat.id} className="text-[13px] py-2 cursor-pointer focus:bg-slate-50">
                    <div className="flex items-center gap-2">
                      <div className={`w-2.5 h-2.5 rounded-full border ${cat.colorClass.split(' ')[0]} ${cat.colorClass.split(' ')[1]}`} />
                      {cat.name}
                    </div>
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            <p className="text-[11px] text-slate-400 mt-1">分类决定了该模板在左侧的分组位置与图谱显示颜色。</p>
          </div>

          <div className="space-y-2">
            <label className="text-[12px] font-bold text-slate-700">业务描述</label>
            <Input 
              value={formData.description || ''} 
              onChange={e => setFormData({...formData, description: e.target.value})}
              className="h-9 text-[13px] bg-white border-slate-200 focus-visible:ring-1 focus-visible:ring-blue-500"
              placeholder="输入一句话简要描述该实体..."
            />
          </div>
        </div>

        <div className="px-5 py-4 border-t bg-white flex justify-end gap-2.5">
          <Button variant="outline" size="sm" onClick={handleCancel} className="h-8 text-[12px] px-4 font-medium">
            取消
          </Button>
          <Button size="sm" onClick={handleSave} className="h-8 text-[12px] px-5 bg-blue-600 hover:bg-blue-700 font-medium shadow-sm">
            {isNew ? '创建模板' : '保存修改'}
          </Button>
        </div>
      </div>
    </div>
  );
}
