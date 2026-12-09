import { test, expect } from '../fixtures/test';

test('UI-001 accepted order survives reload and matches the API record', async ({ intake, page, request, orderInput }, testInfo) => {
  await intake.fillOrder({ ...orderInput, testCode: 'CRP', priority: 'urgent' });
  const createdResponse = page.waitForResponse(
    response => response.url().endsWith('/api/orders') && response.request().method() === 'POST',
  );
  // Enter in the patient field exercises native keyboard form submission.
  await intake.patientRef.press('Enter');
  const response = await createdResponse;
  expect(response.status()).toBe(201);
  const created: { id: string; external_reference: string } = await response.json();
  expect(created.id).toMatch(/^[0-9a-f-]{36}$/i);
  const row = intake.rowFor(created.id);
  await expect(row).toContainText(orderInput.patientRef);
  await expect(row).toContainText('CRP');
  await expect(row).toContainText('urgent');
  await expect(row).toContainText('accepted');
  await expect(row).toContainText(created.external_reference);
  await expect(intake.orderStatus).toContainText('Order accepted');

  const readback = await request.get(`/api/orders/${created.id}`);
  expect(readback.status()).toBe(200);
  expect(await readback.json()).toMatchObject({
    id: created.id, patient_ref: orderInput.patientRef, test_code: 'CRP', priority: 'urgent', status: 'accepted',
  });
  await page.reload();
  await expect(intake.rowFor(created.id)).toBeVisible();
  await testInfo.attach('accepted-order', { body: await page.screenshot({ fullPage: true }), contentType: 'image/png' });
});

test('UI-002 invalid patient reference is blocked before an API request', async ({ intake, page, orderInput }) => {
  let submissions = 0;
  page.on('request', request => {
    if (request.method() === 'POST' && request.url().endsWith('/api/orders')) submissions += 1;
  });
  await intake.fillOrder({ ...orderInput, patientRef: 'real-patient-name' });
  await intake.submit();
  await expect(intake.patientRef).toBeFocused();
  expect(await intake.patientRef.evaluate(element => (element as HTMLInputElement).validity.patternMismatch)).toBe(true);
  expect(submissions).toBe(0);
  await expect(intake.orderStatus).toBeEmpty();
});

test('UI-003 intercepted gateway failure preserves input and a real retry succeeds', async ({ intake, page, orderInput }) => {
  // This route interception checks frontend resilience; Python integration tests
  // exercise the actual HTTP gateway and its 502/504 translation.
  await page.route('**/api/orders', async route => {
    if (route.request().method() === 'POST') {
      await route.fulfill({ status: 502, json: { detail: 'Lab service unavailable' } });
    } else {
      await route.continue();
    }
  });
  await intake.fillOrder(orderInput);
  await intake.submit();
  await expect(intake.error).toHaveText('Order could not be confirmed. Check its status before submitting again.');
  await expect(intake.patientRef).toHaveValue(orderInput.patientRef);
  await expect(intake.submitButton).toBeEnabled();

  await page.unroute('**/api/orders');
  await intake.submit();
  await expect(intake.orderStatus).toContainText('Order accepted');
  await expect(intake.error).toBeHidden();
});

test('UI-004 pending submission disables the button and sends only one order', async ({ intake, page, orderInput }) => {
  let releaseRequest!: () => void;
  const released = new Promise<void>(resolve => { releaseRequest = resolve; });
  let submissions = 0;
  await page.route('**/api/orders', async route => {
    if (route.request().method() === 'POST') {
      submissions += 1;
      await released;
    }
    await route.continue();
  });
  await intake.fillOrder(orderInput);
  await intake.submit();
  try {
    await expect(page.getByRole('button', { name: 'Submitting order' })).toBeDisabled();
    await expect.poll(() => submissions).toBe(1);
    // A second submit event checks the guard as well as native button disabling.
    await page.locator('#order-form').dispatchEvent('submit');
    expect(submissions).toBe(1);
  } finally {
    releaseRequest();
  }
  await expect(intake.orderStatus).toContainText('Order accepted');
  expect(submissions).toBe(1);
});

test('UI-005 list loading failure offers an accessible retry', async ({ page }) => {
  await page.route('**/api/orders', route => route.fulfill({ status: 503, json: { detail: 'Unavailable' } }));
  await page.goto('/');
  const error = page.getByRole('alert', { name: 'Orders loading error' });
  await expect(error).toContainText('Orders could not be loaded');
  await page.unroute('**/api/orders');
  await page.getByRole('button', { name: 'Retry loading orders' }).click();
  await expect(error).toBeHidden();
  await expect(page.getByRole('status', { name: 'Orders loading status' })).toContainText(/orders? loaded/);
});

test('UI-006 a lab timeout states the unknown outcome without automatically retrying', async ({ intake, page, orderInput }) => {
  let submissions = 0;
  await page.route('**/api/orders', async route => {
    if (route.request().method() === 'POST') {
      submissions += 1;
      await route.fulfill({ status: 504, json: { detail: 'Lab acknowledgement timed out; order was not stored' } });
    } else {
      await route.continue();
    }
  });
  await intake.fillOrder(orderInput);
  await intake.submit();
  await expect(intake.error).toHaveText('Lab acknowledgement timed out. The lab outcome is unknown. Check before submitting again.');
  await expect(intake.patientRef).toHaveValue(orderInput.patientRef);
  await expect(intake.submitButton).toBeEnabled();
  await expect(intake.orderStatus).toBeEmpty();
  expect(submissions).toBe(1);
});

test('UI-007 a transport failure preserves the unconfirmed order without automatically retrying', async ({ intake, page, orderInput }) => {
  let submissions = 0;
  await page.route('**/api/orders', async route => {
    if (route.request().method() === 'POST') {
      submissions += 1;
      await route.abort('failed');
    } else {
      await route.continue();
    }
  });
  await intake.fillOrder(orderInput);
  await intake.submit();
  await expect(intake.error).toHaveText('Order could not be confirmed. Check its status before submitting again.');
  await expect(intake.patientRef).toHaveValue(orderInput.patientRef);
  await expect(intake.submitButton).toBeEnabled();
  await expect(intake.orderStatus).toBeEmpty();
  expect(submissions).toBe(1);
});

test('UI-008 server validation rejection preserves all inputs and a valid resubmission succeeds', async ({ intake, page, request, orderInput }) => {
  const input = { ...orderInput, testCode: 'CRP', priority: 'urgent' } as const;
  let submissions = 0;
  await page.route('**/api/orders', async route => {
    if (route.request().method() === 'POST') {
      submissions += 1;
      // Model client/server disagreement at the request boundary. FastAPI still
      // validates the altered payload and returns the actual 422 response.
      await route.continue({
        postData: JSON.stringify({ ...route.request().postDataJSON(), test_code: 'UNSUPPORTED' }),
      });
    } else {
      await route.continue();
    }
  });
  await intake.fillOrder(input);
  const rejectedResponse = page.waitForResponse(
    response => response.url().endsWith('/api/orders') && response.request().method() === 'POST',
  );
  await intake.submit();
  expect((await rejectedResponse).status()).toBe(422);
  await expect(intake.error).toHaveText('Order was rejected. Check the form values and try again.');
  await expect(intake.patientRef).toHaveValue(input.patientRef);
  await expect(intake.testCode).toHaveValue(input.testCode);
  await expect(intake.priority).toHaveValue(input.priority);
  await expect(intake.orderStatus).toBeEmpty();
  await expect(intake.submitButton).toBeEnabled();
  expect(submissions).toBe(1);

  await page.unroute('**/api/orders');
  const acceptedResponse = page.waitForResponse(
    response => response.url().endsWith('/api/orders') && response.request().method() === 'POST',
  );
  await intake.submit();
  const response = await acceptedResponse;
  expect(response.status()).toBe(201);
  const created: { id: string } = await response.json();
  await expect(intake.rowFor(created.id)).toContainText(input.patientRef);
  await expect(intake.rowFor(created.id)).toContainText('CRP');
  await expect(intake.rowFor(created.id)).toContainText('urgent');
  await expect(intake.orderStatus).toContainText('Order accepted');
  await expect(intake.error).toBeHidden();
  const readback = await request.get(`/api/orders/${created.id}`);
  expect(readback.status()).toBe(200);
  expect(await readback.json()).toMatchObject({
    id: created.id, patient_ref: input.patientRef, test_code: input.testCode, priority: input.priority, status: 'accepted',
  });
});
