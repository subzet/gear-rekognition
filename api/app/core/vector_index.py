"""
Vector Index Module using FAISS
Stores and searches gear embeddings for similarity matching.
"""

import os
import pickle
import numpy as np
import faiss
from typing import List, Dict, Optional, Tuple


class GearVectorIndex:
    """
    FAISS-based vector index for gear embeddings.

    Stores embeddings with metadata and enables similarity search.
    """

    def __init__(self, embedding_dim: int = 512, metric: str = 'cosine'):
        """
        Initialize the vector index.

        Args:
            embedding_dim: Dimensionality of embeddings (e.g., 512 for CLIP)
            metric: Distance metric ('cosine' or 'euclidean')
        """
        self.embedding_dim = embedding_dim
        self.metric = metric

        # Initialize FAISS index
        if metric == 'cosine':
            # Inner product for normalized vectors = cosine similarity
            self.index = faiss.IndexFlatIP(embedding_dim)
        elif metric == 'euclidean':
            self.index = faiss.IndexFlatL2(embedding_dim)
        else:
            raise ValueError(f"Unknown metric: {metric}")

        # Metadata storage (maps vector_id -> metadata dict)
        self.metadata = {}
        self.next_id = 0

        print(f"Initialized GearVectorIndex with {metric} similarity")

    def add_embedding(
        self,
        embedding: np.ndarray,
        metadata: Dict
    ) -> int:
        """
        Add a single embedding to the index.

        Args:
            embedding: Embedding vector (shape: [embedding_dim])
            metadata: Associated metadata (e.g., photo_id, bbox, date)

        Returns:
            vector_id assigned to this embedding
        """
        # Ensure embedding is the right shape
        if embedding.shape != (self.embedding_dim,):
            raise ValueError(f"Expected shape ({self.embedding_dim},), got {embedding.shape}")

        # Add to FAISS (needs 2D array)
        embedding_2d = embedding.reshape(1, -1).astype('float32')
        self.index.add(embedding_2d)

        # Store metadata
        vector_id = self.next_id
        self.metadata[vector_id] = metadata
        self.next_id += 1

        return vector_id

    def add_batch(
        self,
        embeddings: np.ndarray,
        metadata_list: List[Dict]
    ) -> List[int]:
        """
        Add multiple embeddings in batch.

        Args:
            embeddings: Array of embeddings (shape: [n, embedding_dim])
            metadata_list: List of metadata dicts (length n)

        Returns:
            List of vector_ids
        """
        if len(embeddings) != len(metadata_list):
            raise ValueError("embeddings and metadata_list must have same length")

        # Add to FAISS
        embeddings = embeddings.astype('float32')
        self.index.add(embeddings)

        # Store metadata
        vector_ids = []
        for metadata in metadata_list:
            vector_id = self.next_id
            self.metadata[vector_id] = metadata
            vector_ids.append(vector_id)
            self.next_id += 1

        return vector_ids

    def search(
        self,
        query_embedding: np.ndarray,
        k: int = 10,
        threshold: Optional[float] = None
    ) -> List[Dict]:
        """
        Search for similar embeddings.

        Args:
            query_embedding: Query vector (shape: [embedding_dim])
            k: Number of nearest neighbors to return
            threshold: Optional similarity threshold (filter results)

        Returns:
            List of dicts with 'vector_id', 'similarity', 'metadata'
        """
        if self.index.ntotal == 0:
            return []

        # Ensure query is the right shape
        if query_embedding.shape != (self.embedding_dim,):
            raise ValueError(f"Expected shape ({self.embedding_dim},), got {query_embedding.shape}")

        query_2d = query_embedding.reshape(1, -1).astype('float32')

        # Search FAISS
        distances, indices = self.index.search(query_2d, min(k, self.index.ntotal))

        # Convert to results
        results = []
        for dist, idx in zip(distances[0], indices[0]):
            # FAISS returns -1 for empty slots
            if idx == -1:
                continue

            # Convert distance to similarity
            if self.metric == 'cosine':
                similarity = float(dist)  # Inner product of normalized vectors
            elif self.metric == 'euclidean':
                similarity = 1.0 / (1.0 + float(dist))  # Convert L2 to similarity

            # Apply threshold
            if threshold is not None and similarity < threshold:
                continue

            results.append({
                'vector_id': int(idx),
                'similarity': similarity,
                'metadata': self.metadata.get(int(idx), {})
            })

        return results

    def save(self, save_dir: str):
        """
        Save index and metadata to disk.

        Args:
            save_dir: Directory to save files
        """
        os.makedirs(save_dir, exist_ok=True)

        # Save FAISS index
        index_path = os.path.join(save_dir, 'faiss_index.bin')
        faiss.write_index(self.index, index_path)

        # Save metadata
        metadata_path = os.path.join(save_dir, 'metadata.pkl')
        with open(metadata_path, 'wb') as f:
            pickle.dump({
                'metadata': self.metadata,
                'next_id': self.next_id,
                'embedding_dim': self.embedding_dim,
                'metric': self.metric
            }, f)

        print(f"Saved index to {save_dir} ({self.index.ntotal} vectors)")

    @classmethod
    def load(cls, save_dir: str) -> 'GearVectorIndex':
        """
        Load index and metadata from disk.

        Args:
            save_dir: Directory containing saved files

        Returns:
            GearVectorIndex instance
        """
        # Load metadata
        metadata_path = os.path.join(save_dir, 'metadata.pkl')
        with open(metadata_path, 'rb') as f:
            data = pickle.load(f)

        # Create instance
        instance = cls(
            embedding_dim=data['embedding_dim'],
            metric=data['metric']
        )

        # Load FAISS index
        index_path = os.path.join(save_dir, 'faiss_index.bin')
        instance.index = faiss.read_index(index_path)

        # Restore metadata
        instance.metadata = data['metadata']
        instance.next_id = data['next_id']

        print(f"Loaded index from {save_dir} ({instance.index.ntotal} vectors)")
        return instance

    def get_stats(self) -> Dict:
        """
        Get statistics about the index.

        Returns:
            Dict with stats (total_vectors, embedding_dim, metric)
        """
        return {
            'total_vectors': self.index.ntotal,
            'embedding_dim': self.embedding_dim,
            'metric': self.metric,
            'metadata_count': len(self.metadata)
        }

    def clear(self):
        """
        Clear all vectors and metadata from the index.
        """
        # Reset FAISS index
        if self.metric == 'cosine':
            self.index = faiss.IndexFlatIP(self.embedding_dim)
        elif self.metric == 'euclidean':
            self.index = faiss.IndexFlatL2(self.embedding_dim)

        # Clear metadata
        self.metadata = {}
        self.next_id = 0

        print("Index cleared")
