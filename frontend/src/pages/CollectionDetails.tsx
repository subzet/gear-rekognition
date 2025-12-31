import React, { useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useAuth } from '../context/AuthContext';
import apiClient from '../api/client';
import { Collection, CollectionImage } from '../types';
import { 
  ArrowLeft, 
  Upload, 
  Image as ImageIcon, 
  Loader2, 
  CheckCircle2,
  AlertCircle
} from 'lucide-react';

const CollectionDetails: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const { token } = useAuth();
  const queryClient = useQueryClient();
  const [isUploading, setIsUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState<string | null>(null);

  const { data: collection, isLoading: isCollectionLoading } = useQuery<Collection>({
    queryKey: ['collection', id],
    queryFn: async () => {
      const response = await apiClient.get(`/collections/${id}`);
      return response.data;
    },
  });

  const { data: images, isLoading: isImagesLoading } = useQuery<CollectionImage[]>({
    queryKey: ['collection-images', id],
    queryFn: async () => {
      const response = await apiClient.get(`/collections/${id}/images`);
      return response.data;
    },
  });

  const uploadMutation = useMutation({
    mutationFn: async (files: FileList) => {
      setIsUploading(true);
      const results = [];
      for (let i = 0; i < files.length; i++) {
        const file = files[i];
        setUploadProgress(`Uploading ${i + 1}/${files.length}: ${file.name}...`);
        
        const formData = new FormData();
        formData.append('file', file);
        
        const response = await apiClient.post(`/collections/${id}/images`, formData, {
          headers: { 'Content-Type': 'multipart/form-data' },
        });
        results.push(response.data);
      }
      return results;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['collection', id] });
      queryClient.invalidateQueries({ queryKey: ['collection-images', id] });
      setUploadProgress(null);
      setIsUploading(false);
    },
    onError: () => {
      setUploadProgress('Error uploading images');
      setIsUploading(false);
    }
  });

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files.length > 0) {
      uploadMutation.mutate(e.target.files);
    }
  };

  if (isCollectionLoading) {
    return (
      <div className="flex h-64 items-center justify-center">
        <Loader2 className="h-8 w-8 animate-spin text-primary-600" />
      </div>
    );
  }

  if (!collection) {
    return (
      <div className="text-center py-12">
        <AlertCircle className="mx-auto h-12 w-12 text-red-500" />
        <h3 className="mt-2 text-sm font-semibold text-gray-900">Collection not found</h3>
        <Link to="/" className="mt-4 text-primary-600 hover:text-primary-500">Back to dashboard</Link>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div className="flex items-center space-x-4">
          <Link to="/" className="rounded-full p-2 hover:bg-gray-100 transition-colors">
            <ArrowLeft className="h-5 w-5 text-gray-500" />
          </Link>
          <div>
            <h1 className="text-2xl font-bold text-gray-900">{collection.name}</h1>
            <p className="text-sm text-gray-500">{collection.description}</p>
          </div>
        </div>
        
        <label className="cursor-pointer inline-flex items-center rounded-md bg-primary-600 px-3 py-2 text-sm font-semibold text-white shadow-sm hover:bg-primary-500 transition-colors">
          <Upload className="-ml-0.5 mr-1.5 h-5 w-5" />
          Upload Images
          <input
            type="file"
            multiple
            accept="image/*"
            className="hidden"
            onChange={handleFileChange}
            disabled={isUploading}
          />
        </label>
      </div>

      {uploadProgress && (
        <div className="rounded-md bg-primary-50 p-4 border border-primary-100 flex items-center">
          <Loader2 className="mr-3 h-5 w-5 animate-spin text-primary-600" />
          <p className="text-sm font-medium text-primary-700">{uploadProgress}</p>
        </div>
      )}

      <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5">
        {Array.isArray(images) && images.map((image) => (
          <div key={image.id} className="group relative aspect-square overflow-hidden rounded-lg bg-gray-100">
            <img
              src={image.presigned_url || `/api/v1/collections/${id}/images/${image.id}/file?token=${token}`}
              alt={image.filename}
              className="h-full w-full object-cover transition-opacity group-hover:opacity-75"
              onError={(e) => {
                (e.target as HTMLImageElement).src = 'https://via.placeholder.com/400?text=Image+Error';
              }}
            />
            <div className="absolute inset-x-0 bottom-0 bg-black/50 p-2 text-white opacity-0 transition-opacity group-hover:opacity-100">
              <p className="truncate text-xs">{image.filename}</p>
              <div className="mt-1 flex items-center text-[10px]">
                <CheckCircle2 className="mr-1 h-3 w-3 text-green-400" />
                {image.item_count} items detected
              </div>
            </div>
          </div>
        ))}

        {isImagesLoading && (
          <div className="flex h-40 items-center justify-center col-span-full">
            <Loader2 className="h-6 w-6 animate-spin text-gray-400" />
          </div>
        )}

        {!isImagesLoading && images?.length === 0 && (
          <div className="col-span-full py-12 text-center border-2 border-dashed border-gray-300 rounded-lg">
            <ImageIcon className="mx-auto h-12 w-12 text-gray-400" />
            <h3 className="mt-2 text-sm font-semibold text-gray-900">No images</h3>
            <p className="mt-1 text-sm text-gray-500">Upload images to start detecting gear.</p>
          </div>
        )}
      </div>
    </div>
  );
};

export default CollectionDetails;

