// Optional E2E test. Start studio.py on 8791 first. Uses Playwright with Chrome.
const {chromium} = require('playwright')
const assert = require('node:assert/strict')
async function verify() {
  const browser = await chromium.launch({executablePath:process.env.CHROME_PATH,
    headless:true,args:['--enable-unsafe-swiftshader']})
  try {
    const page=await browser.newPage({viewport:{width:1440,height:960}})
    const errors=[]
    page.on('pageerror',e=>errors.push(e.message))
    page.on('response',r=>{if(r.status()>=400)errors.push(r.url())})
    await page.goto('http://127.0.0.1:8791/')
    const api=await page.evaluate(async()=>await (await fetch('/api')).json())
    const budget=api.budget
    const tab=i=>page.locator('#nav button').nth(i).click()
    const capture=async name=>{
      await page.waitForTimeout(350)
      assert.doesNotMatch(await page.innerText('body'),/NaN|undefined/)
      await page.screenshot({path:'.cache/'+name+'.png'})
    }
    await page.waitForSelector('#original')
    await capture('gallery')
    for (let i=0;i<11;i++){
      await page.locator('#toolbar button').nth(i).click()
      await page.waitForFunction(()=>document.querySelector('#photo').naturalWidth===2400)
    }
    await tab(1)
    await page.waitForSelector('#plane')
    await capture('inspect')
    await page.locator('#toolbar button').nth(1).click()
    await page.locator('#cut').click()
    await capture('section')
    await tab(2)
    await page.locator('#install').click()
    await capture('service')
    const amount=Number(await page.inputValue('#amount'))
    assert(amount>0 && amount<1000)
    await page.locator('#toolbar button').nth(1).click()
    await page.locator('#amount').evaluate(e=>{e.value=975;e.dispatchEvent(new Event('input'))})
    await capture('door')
    await tab(3)
    await page.waitForSelector('#live tr')
    assert.equal(await page.locator('#live tr').count(),4)
    await capture('drive')
    await page.locator('#toolbar button').nth(2).click()
    await capture('pov')
    await page.locator('#toolbar button').nth(1).click()
    await page.keyboard.down('w')
    await page.waitForFunction(()=>document.querySelector('#phase').textContent.startsWith('Manual'))
    await capture('follow')
    await page.keyboard.up('w')
    await page.waitForFunction(()=>document.querySelector('#phase').textContent.startsWith('Stop'))
    await tab(4)
    await page.selectOption('#wire','RL1')
    assert.match(await page.innerText('#wireinfo'),/RL.SH.1/)
    await capture('harness')
    await page.locator('#locate').click()
    for (const branch of api.leads){
      await page.selectOption('#wire',branch.id)
      assert((await page.innerText('#wireinfo')).includes(branch.dest))
    }
    await tab(6)
    await page.waitForSelector('#net')
    for(let i=0;i<8;i++){
      await page.locator('#toolbar button').nth(i).click()
      await capture('electronics'+i)
    }
    await page.locator('#skin').click()
    await tab(5)
    assert((await page.innerText('#what')).includes(budget.landed.toFixed(2)))
    await page.locator('#bottle').click()
    assert((await page.innerText('#what')).includes(budget.bottle.toFixed(2)))
    await capture('ledger')
    await page.setViewportSize({width:392,height:810})
    await tab(0)
    await capture('mobile')
    // Exercise the real ESP32 page against a simulated endpoint. No device I/O.
    const fs=require('node:fs')
    const html=fs.readFileSync('firmware/pilot.h','utf8').split('R"HTML(')[1].split(')HTML"')[0]
    let posts=[]
    await page.route('http://pilot.test/**',r=>{
       const url=r.request().url()
       if(url.endsWith('/frame'))return r.fulfill({path:'build/sense.png',contentType:'image/png'})
       if(url.endsWith('/drive')){
          posts.push(new URLSearchParams(r.request().postData()).get('move'))
          return r.fulfill({body:'Ready'})
       }
       return r.fulfill({contentType:'text/html',body:html})
    })
    await page.goto('http://pilot.test/')
    await page.waitForFunction(()=>document.getElementById('age').innerText.includes('Live'))
    await page.keyboard.down('w')
    await page.waitForTimeout(230)
    await page.keyboard.up('w')
    await page.waitForTimeout(200)
    assert(posts.includes('W') && posts.at(-1)==='X')
    await capture('remote')
    assert.deepEqual(errors,[])
    console.log(api.rev,'passed gallery, geometry, service, drive, trace and ledger tests')
  } finally {
    await browser.close()
  }
}
verify().catch(e=>{console.error(e);process.exitCode=1})
