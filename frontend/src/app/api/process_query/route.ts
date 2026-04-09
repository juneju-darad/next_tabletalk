// src/app/api/process_query/route.ts

import { NextRequest, NextResponse } from 'next/server';
import { getUserFromToken } from '@/lib/auth';
import { fetchSimilarColumns } from '@/lib/vector_search';

export async function POST(req: NextRequest) {
  try {
    const { prompt } = await req.json();
    const authHeader = req.headers.get('authorization');
    const token = authHeader?.split(' ')[1];

    if (!token) return NextResponse.json({ error: 'Missing token' }, { status: 401 });

    const user = getUserFromToken(token);
    if (!user) return NextResponse.json({ error: 'Invalid token' }, { status: 403 });

    // 🔍 Step 1: Get top-K similar knowledge rows (column descriptions)
    const matches = await fetchSimilarColumns(prompt);

    // 🧠 Step 2: Compose prompt and call LLM (backend)
    const llmResponse = await fetch("http://127.0.0.1:8000/chat", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "Authorization": `Bearer ${user.email}`
      },
      body: JSON.stringify({ query: prompt })
    });

    const llmJson = await llmResponse.json();
    const { generated_sql, explanation_text, result, raw_response } = llmJson;

    return NextResponse.json({
      prompt,
      user,
      matches,
      generated_sql,
      explanation_text,
      result,
      raw_response,
      message: '✅ LLM response and SQL execution complete.'
    });

  } catch (err) {
    console.error('process_query error:', err);
    return NextResponse.json({ error: 'Internal server error' }, { status: 500 });
  }
}