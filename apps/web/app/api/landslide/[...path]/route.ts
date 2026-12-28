import { apiBaseUrl } from "../../../../lib/api";
import { target,publicValue } from "../../../../lib/landslide-proxy";
import { parse } from "../../../../lib/landslide";

const error=(status:number)=>Response.json({}, {status});
export async function GET(request: Request, context: { params: Promise<{ path: string[] }> }) {
  const query = new URL(request.url).searchParams;
  const path = target((await context.params).path,query);
  if(!path)return error(422);
  try {
    const url=new URL("/api/v1/landslide/"+path,apiBaseUrl(process.env.AFET360_WEB_API_BASE_URL));
    url.search=query.toString();
    const response=await fetch(url,{cache:"no-store",redirect:"error",signal:AbortSignal.any([request.signal,AbortSignal.timeout(15000)])});
    if(!response.ok)return error(response.status);
    const reader=response.body?.getReader();
    if(!reader||!response.headers.get("content-type")?.startsWith("application/json"))return error(502);
    const decoder=new TextDecoder();
    let size=0, text="";
    while(true){
      const chunk=await reader.read();
      if(chunk.done)break;
      size+=chunk.value.length;
      if(size>5_000_000){await reader.cancel();return error(413);}
      text+=decoder.decode(chunk.value,{stream:true});
    }
    try{
      const body=JSON.parse(text+decoder.decode(),publicValue);
      parse(path,body);
      return Response.json(body,{headers:{"Cache-Control":"no-store"}});
    }catch{return error(502);}
  }catch{return error(503);}
}
