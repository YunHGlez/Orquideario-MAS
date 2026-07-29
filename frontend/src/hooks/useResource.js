import { useCallback, useEffect, useState } from "react";
import { api } from "../api/client";

export function useResource(path, dependencies = []) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      setData(await api.get(path));
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [path]);

  useEffect(() => {
    load();
    // Dependencies intentionally allow callers to trigger a refresh.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [load, ...dependencies]);

  return { data, loading, error, reload: load };
}
