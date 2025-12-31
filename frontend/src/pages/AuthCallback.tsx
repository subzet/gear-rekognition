import React, { useEffect } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import apiClient from '../api/client';
import { Loader2 } from 'lucide-react';

const AuthCallback: React.FC = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const { login } = useAuth();

  useEffect(() => {
    const handleCallback = async () => {
      const params = new URLSearchParams(location.search);
      const token = params.get('token');

      if (token) {
        try {
          // Fetch user profile with the new token
          const profileResponse = await apiClient.get('/auth/me', {
            headers: { Authorization: `Bearer ${token}` },
          });

          // Log in the user in the context
          login(token, profileResponse.data);
          
          // Redirect to home/dashboard
          navigate('/');
        } catch (err) {
          console.error('Error during OAuth callback:', err);
          navigate('/login?error=oauth_failed');
        }
      } else {
        navigate('/login?error=no_token');
      }
    };

    handleCallback();
  }, [location, login, navigate]);

  return (
    <div className="flex min-h-screen items-center justify-center bg-gray-50">
      <div className="text-center">
        <Loader2 className="mx-auto h-12 w-12 animate-spin text-primary-600" />
        <h2 className="mt-4 text-xl font-semibold text-gray-900">Authenticating...</h2>
        <p className="mt-2 text-gray-600">Please wait while we sign you in.</p>
      </div>
    </div>
  );
};

export default AuthCallback;

