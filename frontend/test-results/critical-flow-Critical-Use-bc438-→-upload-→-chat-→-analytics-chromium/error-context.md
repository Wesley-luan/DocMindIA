# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: critical-flow.spec.ts >> Critical User Flow >> complete flow: register → login → upload → chat → analytics
- Location: e2e\critical-flow.spec.ts:9:3

# Error details

```
Error: page.fill: Target page, context or browser has been closed
Call log:
  - waiting for locator('input[name="email"]')

```

# Test source

```ts
  1   | import { test, expect } from '@playwright/test'
  2   | 
  3   | function uniqueEmail(prefix: string): string {
  4   |   return `${prefix}-${Date.now()}-${Math.random().toString(36).slice(2, 8)}@test.com`
  5   | }
  6   | 
  7   | async function registerAndLogin(page: any, email: string, password: string) {
  8   |   await page.goto('/login')
  9   |   const isRegisterMode = await page.locator('h1:has-text("Criar conta")').isVisible().catch(() => false)
  10  |   if (!isRegisterMode) {
  11  |     await page.click('button:has-text("Cadastre-se")')
> 12  |   }
      |                ^ Error: page.fill: Target page, context or browser has been closed
  13  |   await page.fill('#email', email)
  14  |   await page.fill('#password', password)
  15  |   await page.click('button[type="submit"]')
  16  |   // Wait for navigation to complete - model loading can take 60-90s on first request
  17  |   await page.waitForURL(/\//, { timeout: 180000 })
  18  |   // Wait for sidebar to load and show active nav item
  19  |   await expect(page.locator('aside .nav-item.active').first()).toBeVisible({ timeout: 30000 })
  20  | }
  21  | 
  22  | async function goToDocuments(page: any) {
  23  |   await page.click('button:has-text("Documentos")')
  24  |   await expect(page.locator('h1:has-text("Meus documentos")')).toBeVisible({ timeout: 10000 })
  25  | }
  26  | 
  27  | async function goToAssistant(page: any) {
  28  |   const menuBtn = page.locator('button[aria-label="Menu"], button:has-text("☰")')
  29  |   if (await menuBtn.isVisible().catch(() => false)) {
  30  |     await menuBtn.click()
  31  |   }
  32  |   await page.click('button:has-text("Assistente IA")')
  33  |   // Don't wait for textarea - it only appears after document selection
  34  |   await expect(page.locator('h3:has-text("Selecione um documento"), h3:has-text("Conversa com o documento")')).toBeVisible({ timeout: 10000 })
  35  | }
  36  | 
  37  | async function goToAnalytics(page: any) {
  38  |   await page.click('button:has-text("Analytics")')
  39  |   await expect(page.locator('h1:has-text("Analytics"), h1:has-text("Análise")')).toBeVisible({ timeout: 10000 })
  40  | }
  41  | 
  42  | test.describe('Critical User Flow', () => {
  43  |   test.beforeEach(async ({ page }) => {
  44  |     await page.goto('/')
  45  |     await page.evaluate(() => localStorage.clear())
  46  |   })
  47  | 
  48  |   test('complete flow: register → login → upload → chat → analytics', async ({ page }) => {
  49  |   test.setTimeout(300000)
  50  |     const email = uniqueEmail('flow')
  51  |     await registerAndLogin(page, email, 'senha123')
  52  | 
  53  |     await goToDocuments(page)
  54  |     const fileInput = page.locator('input[type="file"]')
  55  |     // Handle alert before upload
  56  |     page.on('dialog', async dialog => {
  57  |       console.log('Dialog:', dialog.message())
  58  |       await dialog.accept()
  59  |     })
  60  |     // Also log console messages
  61  |     page.on('console', msg => console.log('Console:', msg.text()))
  62  |     await fileInput.setInputFiles({
  63  |       name: 'test.csv',
  64  |       mimeType: 'text/csv',
  65  |       buffer: Buffer.from('nome,idade,cidade\nJoão,30,SP\nMaria,25,RJ\nPedro,35,MG')
  66  |     })
  67  |     // Wait for upload alert and page refresh
  68  |     await page.waitForTimeout(2000)
  69  |     await expect(page.locator('h4.document-item-filename:has-text("test.csv")')).toBeVisible({ timeout: 30000 })
  70  | 
  71  |     // Go to Assistant and select document from sidebar
  72  |     await goToAssistant(page)
  73  |     await page.click('.document-item-name:has-text("test.csv")')
  74  |     await expect(page.locator('h3:has-text("Conversa com o documento")')).toBeVisible({ timeout: 10000 })
  75  | 
  76  |     await page.fill('textarea[placeholder*="pergunta"]', 'Qual a idade média?')
  77  |     // Log network requests
  78  |     page.on('request', req => console.log('REQUEST:', req.method(), req.url()))
  79  |     page.on('response', res => console.log('RESPONSE:', res.status(), res.url()))
  80  |     await page.click('button:has-text("Enviar")')
  81  |     // Wait for AI response containing "média" (not the user's question) - model generation can be slow
  82  |     // First wait for streaming to start (textarea should be disabled)
  83  |     await expect(page.locator('textarea[disabled]')).toBeVisible({ timeout: 10000 })
  84  |     // Then wait for the response to complete (button should be enabled again)
  85  |     await expect(page.locator('button:has-text("Enviar")')).toBeEnabled({ timeout: 180000 })
  86  |     await expect(page.locator('.chat-message.assistant:has-text("média")')).toBeVisible({ timeout: 30000 })
  87  | 
  88  |     await goToAnalytics(page)
  89  |     await expect(page.locator('select')).toBeVisible({ timeout: 10000 })
  90  |     await page.selectOption('select', { index: 1 })
  91  |     await page.click('button:has-text("Gerar Gráficos")')
  92  |     await expect(page.locator('.chart-svg')).toBeVisible({ timeout: 30000 })
  93  |   })
  94  | 
  95  |   test('login persistente após reload', async ({ page }) => {
  96  |     const email = uniqueEmail('persist')
  97  |     await registerAndLogin(page, email, 'senha123')
  98  | 
  99  |     await page.reload()
  100 |     await expect(page).toHaveURL(/\//)
  101 |   })
  102 | })
  103 | 
  104 | test.describe('Responsividade Mobile', () => {
  105 |   test.use({ viewport: { width: 390, height: 844 } })
  106 | 
  107 |   test('sidebar colapsa em mobile', async ({ page }) => {
  108 |     const email = uniqueEmail('mobile')
  109 |     await registerAndLogin(page, email, 'senha123')
  110 | 
  111 |     await page.goto('/')
  112 |     const aside = page.locator('aside')
```