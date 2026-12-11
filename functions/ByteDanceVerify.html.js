export async function onRequest(context) {
  const url = new URL('/ByteDanceVerify', context.request.url);
  const res = await context.env.ASSETS.fetch(new Request(url, context.request));
  return new Response(res.body, {
    status: res.status === 200 ? 200 : res.status,
    headers: { 'content-type': 'text/html; charset=utf-8' },
  });
}
