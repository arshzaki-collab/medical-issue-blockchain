import React, { useEffect, useState } from "react";
import { imagesApi } from "../services/api";

interface AuthImageProps {
  apiPath: string;
  alt: string;
  className?: string;
}

export const AuthImage: React.FC<AuthImageProps> = ({ apiPath, alt, className = "" }) => {
  const [src, setSrc] = useState<string | null>(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    let active = true;
    let objectUrl: string | null = null;
    setError(false);

    imagesApi
      .fetchProtectedBlobUrl(apiPath)
      .then((url) => {
        if (!active) {
          URL.revokeObjectURL(url);
          return;
        }
        objectUrl = url;
        setSrc(url);
      })
      .catch(() => {
        if (active) setError(true);
      });

    return () => {
      active = false;
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [apiPath]);

  if (error) {
    return (
      <div
        className={`flex items-center justify-center bg-slate-100 dark:bg-slate-800 text-xs text-slate-500 p-4 rounded-lg ${className}`}
      >
        Image unavailable
      </div>
    );
  }
  if (!src) {
    return (
      <div
        className={`animate-pulse bg-slate-200 dark:bg-slate-800 rounded-lg ${className}`}
      />
    );
  }
  return <img src={src} alt={alt} className={className} />;
};
