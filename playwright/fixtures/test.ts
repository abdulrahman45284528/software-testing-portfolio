import { test as base, expect } from '@playwright/test';
import { OrderIntakePage, type OrderInput } from '../pages/OrderIntakePage';

interface Fixtures {
  intake: OrderIntakePage;
  orderInput: OrderInput;
}

// Every test owns a browser context. Backend data can be shared safely because
// assertions select a returned UUID rather than relying on row order or count.
export const test = base.extend<Fixtures>({
  intake: async ({ page }, use) => {
    const intake = new OrderIntakePage(page);
    await intake.goto();
    await use(intake);
  },
  orderInput: async ({}, use, testInfo) => {
    const suffix = 1000 + ((testInfo.parallelIndex * 100 + testInfo.repeatEachIndex) % 9000);
    await use({ patientRef: `DEMO-${suffix}`, testCode: 'CBC', priority: 'routine' });
  },
});

export { expect };
