import {createServer} from 'node:http';
import {Readable} from 'node:stream';
import worker from '../sites/medlens/worker/index.js';
const port=Number(process.env.PORT||8000);
createServer(async(req,res)=>{try{const controller=new AbortController();req.on('aborted',()=>controller.abort());const request=new Request(`http://${req.headers.host}${req.url}`,{method:req.method,headers:req.headers,signal:controller.signal,...(['GET','HEAD'].includes(req.method)?{}:{body:Readable.toWeb(req),duplex:'half'})});const response=await worker.fetch(request,{},{});res.writeHead(response.status,Object.fromEntries(response.headers));if(response.body)for await(const chunk of response.body)res.write(chunk);res.end();}catch{res.writeHead(500,{'content-type':'application/json'});res.end('{"detail":"Local adapter error."}');}}).listen(port,'127.0.0.1',()=>console.log(`MedLens hosted adapter: http://127.0.0.1:${port}`));
