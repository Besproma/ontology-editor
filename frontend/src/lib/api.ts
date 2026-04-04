const API_BASE_URL = 'http://localhost:8000/api/v1/editor';

export interface PropertyCategory {
  id: string;
  code: string;
  name_cn: string;
  color?: string;
  sort_order: number;
  is_active: boolean;
}

export interface BusinessTag {
  id: string;
  code: string;
  name_cn: string;
  color?: string;
  icon?: string;
  description?: string;
  is_active: boolean;
}

export interface RelationCategory {
  id: string;
  code: string;
  name_cn: string;
  description?: string;
  sort_order: number;
}

export interface PropertyCategoryPayload {
  id?: string;
  code: string;
  name_cn: string;
  color?: string;
  sort_order?: number;
  is_active?: boolean;
}

export interface BusinessTagPayload {
  id?: string;
  code: string;
  name_cn: string;
  color?: string;
  icon?: string;
  description?: string;
  is_active?: boolean;
}

export async function fetchPropertyCategories(): Promise<PropertyCategory[]> {
  const response = await fetch(`${API_BASE_URL}/categories/properties`);
  if (!response.ok) {
    throw new Error('Failed to fetch property categories');
  }
  return response.json();
}

export async function fetchBusinessTags(): Promise<BusinessTag[]> {
  const response = await fetch(`${API_BASE_URL}/tags/business`);
  if (!response.ok) {
    throw new Error('Failed to fetch business tags');
  }
  return response.json();
}

export async function fetchRelationCategories(): Promise<RelationCategory[]> {
  const response = await fetch(`${API_BASE_URL}/categories/relations`);
  if (!response.ok) {
    throw new Error('Failed to fetch relation categories');
  }
  return response.json();
}

export async function upsertPropertyCategory(payload: PropertyCategoryPayload): Promise<PropertyCategory> {
  const response = await fetch(`${API_BASE_URL}/categories/properties`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    throw new Error('Failed to save property category');
  }
  return response.json();
}

export async function deletePropertyCategory(categoryId: string): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/categories/properties/${categoryId}`, {
    method: 'DELETE',
  });
  if (!response.ok) {
    throw new Error('Failed to delete property category');
  }
}

export async function upsertBusinessTag(payload: BusinessTagPayload): Promise<BusinessTag> {
  const response = await fetch(`${API_BASE_URL}/tags/business`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    throw new Error('Failed to save business tag');
  }
  return response.json();
}

export async function deleteBusinessTag(tagId: string): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/tags/business/${tagId}`, {
    method: 'DELETE',
  });
  if (!response.ok) {
    throw new Error('Failed to delete business tag');
  }
}
