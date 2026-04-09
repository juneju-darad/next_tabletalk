// /src/lib/api.ts

export interface ProcessResponse {
  sql: string | null;
  explanation: string | null;
  message: string;
  result: Record<string, unknown>[];
  raw: string | null;
  error: string | null;
}

const API_BASE = process.env.NEXT_PUBLIC_API_BASE || 'http://127.0.0.1:8000';

/**
 * Sends a user query to the backend `/chat` endpoint.
 * 
 * - Retrieves user's email from localStorage for authentication.
 * - Sends the query payload as POST with the Authorization header.
 * - Returns generated SQL, explanation, optional result data, or handles structured errors.
 *
 * Error handling:
 * - If the backend responds with non-OK status, logs the parsed error.
 * - If backend response can't be parsed, shows fallback raw response.
 */
export async function processQuery(query: string): Promise<ProcessResponse> {
  const userEmail = localStorage.getItem('userEmail');
  if (!userEmail) {
    throw new Error("User is not logged in. Missing email in localStorage.");
  }

  const response = await fetch(`${API_BASE}/chat`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${userEmail}`,
    },
    body: JSON.stringify({ query }),
  });

  if (!response.ok) {
    const errorText = await response.text();
    let errorData: Record<string, unknown> = {};
    try {
      errorData = JSON.parse(errorText) as Record<string, unknown>;
    } catch {
      console.error("❌ Failed to parse backend error as JSON:", errorText);
      errorData.raw = errorText;
    }

    console.error(
      "🚨 Backend Error:",
      JSON.stringify(errorData, null, 2)
    );

    throw new Error(
      (errorData.error as string) || (errorData.detail as string) || (errorData.raw as string) || '❌ Backend failed with unknown error'
    );
  }

  const data = await response.json().catch(() => {
    console.error("❌ Failed to parse backend response as JSON");
    return {};
  });

  console.log("🔽 Raw backend response:", data);
  console.log("🧪 Parsed backend response result type:", typeof data.result, Array.isArray(data.result), data.result);

  return {
    sql: data.generated_sql || null,
    explanation: data.explanation_text || null,
    message: data.message || data.raw_response || '⚠️ No response generated/api.ts.',
    result: Array.isArray(data.result)
      ? data.result
      : data.result && typeof data.result === 'object'
        ? Object.entries(data.result).map(([k, v]) => ({ [k]: v }))
        : [],
    raw: data.raw_response || null,
    error: data.error || null,
  } as ProcessResponse;
}