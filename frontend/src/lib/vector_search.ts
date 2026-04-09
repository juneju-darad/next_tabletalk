// src/lib/vector_search.ts


export async function fetchSimilarColumns(prompt: string) {
    const res = await fetch(`${process.env.NEXT_PUBLIC_API_BASE}/vector_search`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ prompt }),
    });
  
    if (!res.ok) {
      const error = await res.json();
      throw new Error(error?.error || 'Vector search failed');
    }
  
    const { matches } = await res.json();
    return matches;
  }