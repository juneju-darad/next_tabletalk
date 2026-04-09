// src/lib/nebius.ts
// Minimal stub so the module compiles. Replace with your real implementation later.

export interface NebiusEmbeddingsOptions {
    apiKey?: string;
    endpoint?: string;
    model?: string;
    timeoutMs?: number;
  }
  
  export class NebiusEmbeddings {
    private apiKey?: string;
    private endpoint?: string;
    private model?: string;
    private timeoutMs: number;
  
    constructor(opts: NebiusEmbeddingsOptions = {}) {
      this.apiKey = opts.apiKey ?? process.env.NEBIUS_API_KEY;
      this.endpoint = opts.endpoint ?? process.env.NEBIUS_EMBEDDINGS_ENDPOINT;
      this.model = opts.model ?? process.env.NEBIUS_EMBEDDINGS_MODEL ?? 'text-embedding';
      this.timeoutMs = opts.timeoutMs ?? 15000;
    }
  
    // TODO: Call the real Nebius embeddings API.
    async embedDocuments(texts: string[]): Promise<number[][]> {
      const dim = 384;
      return texts.map(() => Array.from({ length: dim }, () => 0));
    }
  
    async embedQuery(text: string): Promise<number[]> {
      void text;
      const dim = 384;
      return Array.from({ length: dim }, () => 0);
    }
  }