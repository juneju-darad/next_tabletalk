import jwt from 'jsonwebtoken';


export function getUser() {
  if (typeof window === 'undefined') return null
  const raw = localStorage.getItem('tt_user')
  return raw ? JSON.parse(raw) : null
}

export function setUser(user: { name: string; department: string }) {
  localStorage.setItem('tt_user', JSON.stringify(user))
}

export function clearUser() {
  localStorage.removeItem('tt_user')
  localStorage.removeItem('tt_token')
}


const JWT_SECRET = process.env.JWT_SECRET || 'your-fallback-secret';

export function getUserFromToken(token: string): {
  email: string;
  department: string;
  role: string;
} | null {
  try {
    const decoded = jwt.verify(token, JWT_SECRET) as {
      email: string;
      department: string;
      role: string;
    };
    return decoded;
  } catch (err) {
    console.error('Invalid token:', err);
    return null;
  }
}