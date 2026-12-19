import { useEffect, useState } from "react";
import { fetchBlob } from "../api/api";

// Downloads a protected file (with the login token) and returns a URL the browser can show.
export function useBlobUrl(path) {
  const [state, setState] = useState({ path: null, url: null, type: "", error: false });

  useEffect(() => {
    if (!path) return undefined;
    let alive = true;
    let objectUrl = null;
    fetchBlob(path)
      .then((blob) => {
        if (!alive) return;
        objectUrl = URL.createObjectURL(blob);
        setState({ path, url: objectUrl, type: blob.type, error: false });
      })
      .catch(() => alive && setState({ path, url: null, type: "", error: true }));
    return () => {
      alive = false;
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [path]);

  const current = state.path === path;
  return {
    url: current ? state.url : null,
    type: current ? state.type : "",
    error: current ? state.error : false,
  };
}
