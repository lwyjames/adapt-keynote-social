async ([raw,w,h,bg,mode,lines])=>{
  const im = new Image()
  im.src='data:image/png;base64,'+raw
  await im.decode()
  const canvas=document.createElement('canvas')
  canvas.width=w
  canvas.height=h
  const c=canvas.getContext('2d')
  c.fillStyle=bg
  c.fillRect(0,0,w,h)
  const scale=Math.min(.90*w/im.width,.66*h/im.height)
  const W=im.width*scale,H=im.height*scale
  c.imageSmoothingQuality='high'
  c.drawImage(im,(w-W)/2,.46*h-H/2,W,H)
  const luma=[1,3,5].reduce((v,i,n)=>v+[.2126,.7152,.0722][n]*parseInt(bg.slice(i,i+2),16),0)
  c.fillStyle=luma>146?'#101319':'#ffffff'
  c.textAlign='center'
  c.textBaseline='middle'
  function line(text,y,size){
    for(;size>=w*.032;--size){
      c.font='600 '+size+'px "PingFang SC","Microsoft YaHei","Noto Sans CJK SC",sans-serif'
      if(c.measureText(text).width<.84*w){
        c.fillText(text,w/2,y*h)
        return
      }
    }
    throw Error('字幕过长，请分行或改写')
  }
  if(mode!=='normal')line(mode==='hold'?'定格':'复看',.081,w*.04)
  lines.forEach((msg,i)=>line(msg,.864+(i-(lines.length-1)/2)*.05,w*.055))
  return canvas.toDataURL('image/png').split(',')[1]
}
