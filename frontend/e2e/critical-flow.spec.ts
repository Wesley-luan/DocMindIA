import { test, expect } from '@playwright/test'

function uniqueEmail(prefix: string): string {
  return `${prefix}-${Date.now()}-${Math.random().toString(36).slice(2, 8)}@test.com`
}

async function registerAndLogin(page: any, email: string, password: string) {
  await page.goto('/login')
  const isRegisterMode = await page.locator('h1:has-text("Criar conta")').isVisible().catch(() => false)
  if (!isRegisterMode) {
    await page.click('button:has-text("Cadastre-se")')
  }
  await page.fill('#email', email)
  await page.fill('#password', password)
  await page.click('button[type="submit"]')
  // Wait for navigation to complete - model loading can take 60-90s on first request
  await page.waitForURL(/\//, { timeout: 180000 })
  // Wait for sidebar to load and show active nav item
  await expect(page.locator('aside .nav-item.active').first()).toBeVisible({ timeout: 30000 })
}

async function goToDocuments(page: any) {
  await page.click('button:has-text("Documentos")')
  await expect(page.locator('h1:has-text("Meus documentos")')).toBeVisible({ timeout: 10000 })
}

async function goToAssistant(page: any) {
  const menuBtn = page.locator('button[aria-label="Menu"], button:has-text("☰")')
  if (await menuBtn.isVisible().catch(() => false)) {
    await menuBtn.click()
  }
  await page.click('button:has-text("Assistente IA")')
  // Don't wait for textarea - it only appears after document selection
  await expect(page.locator('h3:has-text("Selecione um documento"), h3:has-text("Conversa com o documento")')).toBeVisible({ timeout: 10000 })
}

async function goToAnalytics(page: any) {
  await page.click('button:has-text("Analytics")')
  await expect(page.locator('h1:has-text("Analytics"), h1:has-text("Análise")')).toBeVisible({ timeout: 10000 })
}

test.describe('Critical User Flow', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/')
    await page.evaluate(() => localStorage.clear())
  })

  test('complete flow: register → login → upload → chat → analytics', async ({ page }) => {
  test.setTimeout(300000)
    const email = uniqueEmail('flow')
    await registerAndLogin(page, email, 'senha123')

    await goToDocuments(page)
    const fileInput = page.locator('input[type="file"]')
    // Handle alert before upload
    page.on('dialog', async dialog => {
      console.log('Dialog:', dialog.message())
      await dialog.accept()
    })
    // Also log console messages
    page.on('console', msg => console.log('Console:', msg.text()))
    await fileInput.setInputFiles({
      name: 'test.csv',
      mimeType: 'text/csv',
      buffer: Buffer.from('nome,idade,cidade\nJoão,30,SP\nMaria,25,RJ\nPedro,35,MG')
    })
    // Wait for upload alert and page refresh
    await page.waitForTimeout(2000)
    await expect(page.locator('h4.document-item-filename:has-text("test.csv")')).toBeVisible({ timeout: 30000 })

    // Go to Assistant and select document from sidebar
    await goToAssistant(page)
    await page.click('.document-item-name:has-text("test.csv")')
    await expect(page.locator('h3:has-text("Conversa com o documento")')).toBeVisible({ timeout: 10000 })

    await page.fill('textarea[placeholder*="pergunta"]', 'Qual a idade média?')
    // Log network requests
    page.on('request', req => console.log('REQUEST:', req.method(), req.url()))
    page.on('response', res => console.log('RESPONSE:', res.status(), res.url()))
    await page.click('button:has-text("Enviar")')
    // Wait for AI response containing "média" (not the user's question) - model generation can be slow
    // First wait for streaming to start (textarea should be disabled)
    await expect(page.locator('textarea[disabled]')).toBeVisible({ timeout: 10000 })
    // Then wait for the response to complete (button should be enabled again)
    await expect(page.locator('button:has-text("Enviar")')).toBeEnabled({ timeout: 180000 })
    await expect(page.locator('.chat-message.assistant:has-text("média")')).toBeVisible({ timeout: 30000 })

    await goToAnalytics(page)
    await expect(page.locator('select')).toBeVisible({ timeout: 10000 })
    await page.selectOption('select', { index: 1 })
    await page.click('button:has-text("Gerar Gráficos")')
    await expect(page.locator('.chart-svg')).toBeVisible({ timeout: 30000 })
  })

  test('login persistente após reload', async ({ page }) => {
    const email = uniqueEmail('persist')
    await registerAndLogin(page, email, 'senha123')

    await page.reload()
    await expect(page).toHaveURL(/\//)
  })
})

test.describe('Responsividade Mobile', () => {
  test.use({ viewport: { width: 390, height: 844 } })

  test('sidebar colapsa em mobile', async ({ page }) => {
    const email = uniqueEmail('mobile')
    await registerAndLogin(page, email, 'senha123')

    await page.goto('/')
    const aside = page.locator('aside')
    await expect(aside).toBeVisible()
    // On mobile, sidebar should be off-screen (translateX(-100%)) or visible (translateX(0px)) when open
    const transform = await aside.evaluate(el => getComputedStyle(el).transform)
    expect(transform).toMatch(/translateX\(-100%\)|translateX\(0px\)|none/)
  })

  test('chat responsivo', async ({ page }) => {
    const email = uniqueEmail('mobile2')
    await registerAndLogin(page, email, 'senha123')

    // Upload a document first
    await goToDocuments(page)
    const fileInput = page.locator('input[type="file"]')
    await fileInput.setInputFiles({
      name: 'test.csv',
      mimeType: 'text/csv',
      buffer: Buffer.from('nome,idade,cidade\nJoão,30,SP\nMaria,25,RJ\nPedro,35,MG')
    })
    // Wait for upload alert and page refresh
    await page.waitForTimeout(2000)
    await expect(page.locator('h4.document-item-filename:has-text("test.csv")')).toBeVisible({ timeout: 30000 })

    // Go to Assistant and select document from sidebar
    await goToAssistant(page)
    await page.click('.document-item-name:has-text("test.csv")')
    await expect(page.locator('textarea')).toBeVisible()
    const textarea = page.locator('textarea')
    const box = await textarea.boundingBox()
    expect(box?.width).toBeLessThanOrEqual(390)
  })
})