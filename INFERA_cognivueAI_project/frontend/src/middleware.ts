import { NextResponse } from 'next/server';
import type { NextRequest } from 'next/server';

export function middleware(request: NextRequest) {
  const tokenCookie = request.cookies.get('token');
  const token = tokenCookie?.value;
  const isAuthenticated = Boolean(
    token && 
    token.trim() !== '' && 
    token !== 'undefined' && 
    token !== 'null'
  );
  
  const isAuthPage = request.nextUrl.pathname === '/login' || request.nextUrl.pathname === '/signup';
  
  if (!isAuthenticated && !isAuthPage) {
    return NextResponse.redirect(new URL('/login', request.url));
  }
  
  if (isAuthenticated && isAuthPage) {
    return NextResponse.redirect(new URL('/dashboard', request.url));
  }
  
  return NextResponse.next();
}

export const config = {
  matcher: [
    '/',
    '/dashboard',
    '/dashboard/:path*',
    '/documents',
    '/documents/:path*',
    '/collections',
    '/collections/:path*',
    '/compare',
    '/compare/:path*',
    '/extract',
    '/extract/:path*',
    '/knowledge',
    '/knowledge/:path*',
    '/settings',
    '/settings/:path*',
    '/learn',
    '/learn/:path*',
    '/videos',
    '/videos/:path*',
    '/research',
    '/research/:path*',
    '/login',
    '/signup'
  ],
};
