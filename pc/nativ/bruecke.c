// NGX bestimmt den Aufrufer ueber dessen DLL. Vom .NET-JIT erzeugter Code gehoert zu keiner DLL, daher laufen die Aufrufe hier durch.
typedef void *P; typedef unsigned U;
#define X __declspec(dllexport)
X U b_init(U (*f)(P,int,P,P,P,int,P), P a, int b, P c, P d, P e, int g, P h) { volatile U r = f(a, b, c, d, e, g, h); return r; }
X U b_1(U (*f)(P), P a) { volatile U r = f(a); return r; }
X U b_neu(U (*f)(P,int,P,P), P a, int b, P c, P d) { volatile U r = f(a, b, c, d); return r; }
X U b_rechne(U (*f)(P,P,P,P), P a, P b, P c, P d) { volatile U r = f(a, b, c, d); return r; }
