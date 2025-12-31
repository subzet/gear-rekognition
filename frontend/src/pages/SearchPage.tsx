import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import apiClient from '../api/client';
import { Collection, SearchResult } from '../types';
import { 
  Search as SearchIcon, 
  Upload, 
  Loader2, 
  Filter,
  Package,
  ExternalLink
} from 'lucide-react';

const SearchPage: React.FC = () => {
  const { token } = useAuth();
  const [selectedCollections, setSelectedCollections] = useState<string[]>([]);
  const [itemType, setItemType] = useState<string>('');
  const [queryImage, setQueryImage] = useState<File | null>(null);
  const [queryPreview, setQueryPreview] = useState<string | null>(null);
  const [isSearching, setIsSearching] = useState(false);
  const [results, setResults] = useState<SearchResult[] | null>(null);
  const [queryInfo, setQueryInfo] = useState<{ type: string; confidence: number; bbox: number[] } | null>(null);
  const [error, setError] = useState<string | null>(null);

  const { data: collections } = useQuery<Collection[]>({
    queryKey: ['collections'],
    queryFn: async () => {
      const response = await apiClient.get('/collections');
      return response.data;
    },
  });

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const file = e.target.files[0];
      setQueryImage(file);
      setQueryPreview(URL.createObjectURL(file));
      setResults(null);
      setError(null);
    }
  };

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!queryImage || selectedCollections.length === 0) {
      setError('Please select at least one collection and upload an image.');
      return;
    }

    setIsSearching(true);
    setError(null);

    const formData = new FormData();
    formData.append('file', queryImage);
    
    try {
      const response = await apiClient.post('/search', formData, {
        params: {
          collection_ids: selectedCollections.join(','),
          item_type: itemType || undefined,
        },
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      setResults(response.data.results);
      setQueryInfo(response.data.query_item);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Error performing search');
    } finally {
      setIsSearching(false);
    }
  };

  const toggleCollection = (id: string) => {
    setSelectedCollections(prev => 
      prev.includes(id) ? prev.filter(c => c !== id) : [...prev, id]
    );
  };

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold text-gray-900 text-center mb-8">Similarity Search</h1>
      
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Search Controls */}
        <div className="lg:col-span-1 space-y-6">
          <div className="bg-white p-6 rounded-xl border border-gray-200 shadow-sm space-y-6">
            <div>
              <label className="block text-sm font-semibold text-gray-700 mb-3 flex items-center">
                <Filter className="mr-2 h-4 w-4" />
                Select Collections
              </label>
              <div className="space-y-2 max-h-48 overflow-y-auto p-1">
                {collections?.map(c => (
                  <label key={c.id} className="flex items-center p-2 rounded-md hover:bg-gray-50 cursor-pointer border border-transparent hover:border-gray-200">
                    <input
                      type="checkbox"
                      className="h-4 w-4 rounded border-gray-300 text-primary-600 focus:ring-primary-600"
                      checked={selectedCollections.includes(c.id)}
                      onChange={() => toggleCollection(c.id)}
                    />
                    <span className="ml-3 text-sm text-gray-700">{c.name}</span>
                  </label>
                ))}
              </div>
            </div>

            <div>
              <label className="block text-sm font-semibold text-gray-700 mb-3">Item Type</label>
              <select
                className="w-full rounded-md border-gray-300 shadow-sm focus:border-primary-500 focus:ring-primary-500 sm:text-sm"
                value={itemType}
                onChange={(e) => setItemType(e.target.value)}
              >
                <option value="">Any</option>
                <option value="jacket">Jacket</option>
                <option value="pants">Pants</option>
              </select>
            </div>

            <div className="space-y-4">
              <label className="block text-sm font-semibold text-gray-700">Query Image</label>
              {queryPreview ? (
                <div className="relative aspect-square rounded-lg overflow-hidden border border-gray-200">
                  <img src={queryPreview} alt="Preview" className="w-full h-full object-cover" />
                  <button
                    onClick={() => { setQueryPreview(null); setQueryImage(null); }}
                    className="absolute top-2 right-2 bg-white/80 p-1.5 rounded-full hover:bg-white text-gray-600 shadow-sm"
                  >
                    <Filter className="h-4 w-4 rotate-45" />
                  </button>
                </div>
              ) : (
                <label className="flex flex-col items-center justify-center aspect-square border-2 border-dashed border-gray-300 rounded-lg cursor-pointer hover:bg-gray-50 transition-colors">
                  <Upload className="h-10 w-10 text-gray-400 mb-2" />
                  <span className="text-sm text-gray-500">Upload search image</span>
                  <input type="file" className="hidden" accept="image/*" onChange={handleFileChange} />
                </label>
              )}
            </div>

            <button
              onClick={handleSearch}
              disabled={isSearching || !queryImage || selectedCollections.length === 0}
              className="w-full inline-flex items-center justify-center rounded-md bg-primary-600 px-4 py-3 text-sm font-semibold text-white shadow-sm hover:bg-primary-500 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary-600 disabled:opacity-50 transition-all"
            >
              {isSearching ? (
                <Loader2 className="mr-2 h-5 w-5 animate-spin" />
              ) : (
                <SearchIcon className="mr-2 h-5 w-5" />
              )}
              Search Similar Items
            </button>
            
            {error && <p className="text-xs text-red-600 text-center">{error}</p>}
          </div>
        </div>

        {/* Results Area */}
        <div className="lg:col-span-2">
          {isSearching ? (
            <div className="flex flex-col items-center justify-center h-96 space-y-4">
              <Loader2 className="h-12 w-12 animate-spin text-primary-600" />
              <p className="text-gray-500 font-medium animate-pulse">Analyzing image and searching collections...</p>
            </div>
          ) : results ? (
            <div className="space-y-6">
              <div className="flex items-center justify-between">
                <div>
                  <h2 className="text-xl font-bold text-gray-900">{results.length} Results Found</h2>
                  {queryInfo && (
                    <p className="text-sm text-gray-500 mt-1">
                      Detected a <span className="font-semibold">{queryInfo.type}</span> with {Math.round(queryInfo.confidence * 100)}% confidence
                    </p>
                  )}
                </div>
                <div className="text-sm text-gray-500 bg-gray-100 px-3 py-1 rounded-full">
                  Sorted by similarity
                </div>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-6">
                {Array.isArray(results) && results.map((result, idx) => (
                  <div key={`${result.item_id}-${idx}`} className="bg-white rounded-xl border border-gray-200 overflow-hidden shadow-sm hover:shadow-md transition-shadow">
                    <div className="aspect-video relative overflow-hidden bg-gray-100">
                      <img 
                        src={result.presigned_url || `/api/v1/collections/${result.collection_id}/images/${result.image_id}/file?token=${token}`} 
                        alt="Match" 
                        className="w-full h-full object-cover"
                      />
                      <div className="absolute top-2 right-2 bg-black/60 backdrop-blur-sm text-white px-2 py-1 rounded text-xs font-bold">
                        {Math.round(result.similarity * 100)}% Match
                      </div>
                    </div>
                    <div className="p-4 space-y-3">
                      <div className="flex items-center justify-between">
                        <span className="inline-flex items-center rounded-full bg-primary-100 px-2.5 py-0.5 text-xs font-medium text-primary-800 uppercase tracking-wider">
                          {result.item_type}
                        </span>
                        <Link 
                          to={`/collections/${result.collection_id}`}
                          className="text-gray-400 hover:text-primary-600 transition-colors"
                        >
                          <ExternalLink className="h-4 w-4" />
                        </Link>
                      </div>
                      <div className="flex items-center text-sm text-gray-500">
                        <Package className="mr-1.5 h-4 w-4" />
                        Collection: {collections?.find(c => c.id === result.collection_id)?.name || 'Unknown'}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <div className="flex flex-col items-center justify-center h-96 border-2 border-dashed border-gray-300 rounded-xl bg-gray-50">
              <SearchIcon className="h-16 w-16 text-gray-300 mb-4" />
              <h3 className="text-lg font-medium text-gray-900">Start Your Search</h3>
              <p className="text-gray-500 text-center max-w-xs mt-2">
                Select collections and upload an image to find similar gear in your inventory.
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default SearchPage;

