import type { EntityCategory } from '@/lib/api';
import type { EntityCategoryData, VisColor } from '@/store/editorStore';

export type EditorCategoryTheme = {
  id: string;
  color: string;
  aliases: string[];
  bgClass: string;
  borderClass: string;
  textClass: string;
  hoverBgClass: string;
  visColor: VisColor;
};

export const PRESET_CATEGORY_THEMES: EditorCategoryTheme[] = [
  {
    id: 'emerald',
    color: '#10B981',
    aliases: ['#10B981', '#70AD47'],
    bgClass: 'bg-emerald-100',
    borderClass: 'border-emerald-500',
    textClass: 'text-emerald-900',
    hoverBgClass: 'hover:bg-emerald-50/50',
    visColor: {
      background: '#d1fae5',
      border: '#10b981',
      highlight: { background: '#a7f3d0', border: '#059669' },
    },
  },
  {
    id: 'blue',
    color: '#3B82F6',
    aliases: ['#3B82F6', '#4472C4'],
    bgClass: 'bg-blue-100',
    borderClass: 'border-blue-500',
    textClass: 'text-blue-900',
    hoverBgClass: 'hover:bg-blue-50/50',
    visColor: {
      background: '#dbeafe',
      border: '#3b82f6',
      highlight: { background: '#bfdbfe', border: '#2563eb' },
    },
  },
  {
    id: 'amber',
    color: '#F59E0B',
    aliases: ['#F59E0B', '#ED7D31'],
    bgClass: 'bg-amber-100',
    borderClass: 'border-amber-500',
    textClass: 'text-amber-900',
    hoverBgClass: 'hover:bg-amber-50/50',
    visColor: {
      background: '#fef3c7',
      border: '#f59e0b',
      highlight: { background: '#fde68a', border: '#d97706' },
    },
  },
  {
    id: 'purple',
    color: '#A855F7',
    aliases: ['#A855F7', '#7030A0'],
    bgClass: 'bg-purple-100',
    borderClass: 'border-purple-500',
    textClass: 'text-purple-900',
    hoverBgClass: 'hover:bg-purple-50/50',
    visColor: {
      background: '#f3e8ff',
      border: '#a855f7',
      highlight: { background: '#e9d5ff', border: '#9333ea' },
    },
  },
  {
    id: 'rose',
    color: '#F43F5E',
    aliases: ['#F43F5E'],
    bgClass: 'bg-rose-100',
    borderClass: 'border-rose-500',
    textClass: 'text-rose-900',
    hoverBgClass: 'hover:bg-rose-50/50',
    visColor: {
      background: '#ffe4e6',
      border: '#f43f5e',
      highlight: { background: '#fecdd3', border: '#e11d48' },
    },
  },
  {
    id: 'cyan',
    color: '#06B6D4',
    aliases: ['#06B6D4', '#00B0F0'],
    bgClass: 'bg-cyan-100',
    borderClass: 'border-cyan-500',
    textClass: 'text-cyan-900',
    hoverBgClass: 'hover:bg-cyan-50/50',
    visColor: {
      background: '#cffafe',
      border: '#06b6d4',
      highlight: { background: '#a5f3fc', border: '#0891b2' },
    },
  },
  {
    id: 'slate',
    color: '#64748B',
    aliases: ['#64748B', '#A5A5A5', '#6B7280'],
    bgClass: 'bg-slate-100',
    borderClass: 'border-slate-500',
    textClass: 'text-slate-900',
    hoverBgClass: 'hover:bg-slate-50/50',
    visColor: {
      background: '#f1f5f9',
      border: '#64748b',
      highlight: { background: '#e2e8f0', border: '#475569' },
    },
  },
];

export const DEFAULT_CATEGORY_THEME = PRESET_CATEGORY_THEMES[2];

const normalizeHex = (value?: string | null): string => {
  if (!value) {
    return '';
  }
  return value.trim().toUpperCase();
};

export function buildEditorCode(prefix: string, raw: string, fallback?: string): string {
  const normalized = raw
    .trim()
    .toUpperCase()
    .replace(/[^A-Z0-9]+/g, '_')
    .replace(/^_+|_+$/g, '');
  const fallbackNormalized = fallback
    ? fallback.toUpperCase().replace(/[^A-Z0-9]+/g, '_')
    : '';
  return `${prefix}_${normalized || fallbackNormalized || 'ITEM'}`;
}

export function buildCategoryColorClass(theme: EditorCategoryTheme): string {
  return `${theme.bgClass} ${theme.borderClass} ${theme.textClass}`;
}

export function getCategoryThemeById(themeId: string): EditorCategoryTheme {
  return PRESET_CATEGORY_THEMES.find((theme) => theme.id === themeId) || DEFAULT_CATEGORY_THEME;
}

export function getCategoryThemeByHex(color?: string | null): EditorCategoryTheme {
  const normalized = normalizeHex(color);
  if (!normalized) {
    return DEFAULT_CATEGORY_THEME;
  }
  return (
    PRESET_CATEGORY_THEMES.find((theme) => theme.aliases.includes(normalized)) ||
    DEFAULT_CATEGORY_THEME
  );
}

export function resolveCategoryTheme(
  category: Pick<EntityCategoryData, 'color' | 'colorClass' | 'visColor'>,
): EditorCategoryTheme {
  if (category.color) {
    return getCategoryThemeByHex(category.color);
  }

  if (category.visColor?.border) {
    return getCategoryThemeByHex(category.visColor.border);
  }

  return (
    PRESET_CATEGORY_THEMES.find(
      (theme) =>
        category.colorClass.includes(theme.bgClass) ||
        category.colorClass.includes(theme.borderClass),
    ) || DEFAULT_CATEGORY_THEME
  );
}

export function getCategoryIndicatorClasses(
  category: Pick<EntityCategoryData, 'color' | 'colorClass' | 'visColor'>,
): string {
  const theme = resolveCategoryTheme(category);
  return `${theme.bgClass} ${theme.borderClass}`;
}

export function resolveCategoryHoverClass(
  category: Pick<EntityCategoryData, 'color' | 'colorClass' | 'visColor'>,
): string {
  return resolveCategoryTheme(category).hoverBgClass;
}

export function mapEntityCategoryToStore(
  category: Pick<EntityCategory, 'id' | 'code' | 'name' | 'name_cn' | 'color'>,
): EntityCategoryData {
  const theme = getCategoryThemeByHex(category.color);
  return {
    id: category.id,
    code: category.code,
    name: category.name || category.name_cn,
    color: category.color || theme.color,
    colorClass: buildCategoryColorClass(theme),
    visColor: theme.visColor,
  };
}
