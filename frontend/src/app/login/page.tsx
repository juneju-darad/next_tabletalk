'use client'

import { useState } from 'react'
import type React from 'react'
import { useRouter } from 'next/navigation'

const API_BASE = process.env.NEXT_PUBLIC_API_BASE ?? 'http://127.0.0.1:8000'

export default function LoginPage() {
  const router = useRouter()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [loading, setLoading] = useState(false)
  const [err, setErr] = useState<string | null>(null)

  const onSubmit = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault()
    setErr(null)
    setLoading(true)
    try {
      const res = await fetch(`${API_BASE}/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email, password }),
        cache: 'no-store',
      })
  
      const data = await res.json()
      if (!res.ok) {
        throw new Error(data?.detail || 'Login failed')
      }
  
      const token = data.access_token
      if (!token) throw new Error('Missing access_token')
  
      // ✅ Save to localStorage
      localStorage.setItem('tt_token', token)
  
      // Optional: decode and save user if needed
      const payload = JSON.parse(atob(token.split('.')[1]))
      localStorage.setItem('tt_user', JSON.stringify(payload))
      if (!payload.email || !payload.department) {
        throw new Error('Login succeeded but required user info is missing from token.')
      }
      localStorage.setItem('userEmail', payload.email)
      localStorage.setItem('department', payload.department)
  
      // ✅ Redirect
      router.replace('/chat')
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : 'Login failed'
      setErr(message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-[#0f111a] to-[#111827] flex flex-col items-center justify-center text-white">
      {/* Logo + Title */}
      <div className="flex flex-col items-center mb-6">
        <h1 className="text-4xl font-extrabold bg-gradient-to-r from-purple-400 to-green-300 text-transparent bg-clip-text tracking-tight font-[Poppins]">
          TableTalk
        </h1>
      </div>

      {/* Login Box */}
      <div className="bg-[#111111] p-8 rounded-xl shadow-lg w-[90%] max-w-md">
        <h2 className="text-xl font-semibold text-center mb-6">Sign in</h2>

        <form className="space-y-4" onSubmit={onSubmit}>
          <input
            type="email"
            placeholder="Work email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="w-full px-4 py-3 rounded-md bg-[#1f2937] text-white border border-gray-600 focus:outline-none focus:ring-2 focus:ring-[#6366f1]"
            required
          />
          <input
            type="password"
            placeholder="Password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            className="w-full px-4 py-3 rounded-md bg-[#1f2937] text-white border border-gray-600 focus:outline-none focus:ring-2 focus:ring-[#6366f1]"
            required
          />

          <button
            type="submit"
            disabled={loading}
            className="w-full py-3 rounded-md bg-gradient-to-r from-purple-500 to-teal-400 text-white font-semibold hover:opacity-90 transition disabled:opacity-60"
          >
            {loading ? 'Signing in…' : 'Continue'}
          </button>

          {err && (
            <p className="text-center text-sm text-red-400">
              {err}
            </p>
          )}

          <p className="text-center text-sm text-gray-400 hover:underline cursor-pointer">
            Forgot password?
          </p>
        </form>
      </div>

      {/* Footer */}
      <footer className="mt-8 text-center text-sm text-gray-500">
        <p>© 2025 TableTalk — All rights reserved</p>
        <p>Data Wing | Technology</p>
        <p>NEXT Ventures</p>
      </footer>
    </div>
  )
}