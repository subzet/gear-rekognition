export interface User {
  id: string;
  email: string;
  name?: string;
  subscription_tier: string;
  is_active: boolean;
}

export interface Collection {
  id: string;
  name: string;
  description?: string;
  status: 'created' | 'processing' | 'ready' | 'error';
  image_count: number;
  item_count: number;
  created_at: string;
  updated_at: string;
}

export interface CollectionImage {
  id: string;
  collection_id: string;
  filename: string;
  storage_url: string;
  presigned_url?: string;
  item_count: number;
  created_at: string;
}

export interface DetectedItem {
  id: string;
  image_id: string;
  item_type: 'jacket' | 'pants';
  bbox: number[];
  confidence: number;
}

export interface SearchResult {
  collection_id: string;
  image_id: string;
  item_id: string;
  item_type: string;
  similarity: number;
  filename: string;
  storage_url: string;
  presigned_url?: string;
  bbox: number[];
}

