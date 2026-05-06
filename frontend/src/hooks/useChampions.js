import { useState, useEffect } from 'react';

export default function useChampions() {
  const [champions, setChampions] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch('http://localhost:8000/champions')
      .then(r => r.json())
      .then(data => { setChampions(data); setLoading(false); })
      .catch(() => setLoading(false));
  }, []);

  return { champions, loading };
}
