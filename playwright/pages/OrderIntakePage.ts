import { expect, type Locator, type Page } from '@playwright/test';

export interface OrderInput {
  patientRef: string;
  testCode: 'CBC' | 'CRP';
  priority: 'routine' | 'urgent';
}

export class OrderIntakePage {
  readonly patientRef: Locator;
  readonly testCode: Locator;
  readonly priority: Locator;
  readonly submitButton: Locator;
  readonly orderStatus: Locator;
  readonly error: Locator;
  readonly ordersTable: Locator;

  constructor(readonly page: Page) {
    this.patientRef = page.getByLabel('Synthetic patient reference');
    this.testCode = page.getByLabel('Laboratory test');
    this.priority = page.getByLabel('Priority');
    this.submitButton = page.getByRole('button', { name: 'Submit order', exact: true });
    this.orderStatus = page.getByRole('status', { name: 'Order submission status' });
    this.error = page.getByRole('alert', { name: 'Order submission error' });
    this.ordersTable = page.getByRole('table', { name: 'Accepted laboratory orders' });
  }

  async goto() {
    await this.page.goto('/');
    await expect(this.page.getByRole('heading', { name: 'Laboratory order intake' })).toBeVisible();
  }

  async fillOrder(input: OrderInput) {
    await this.patientRef.fill(input.patientRef);
    await this.testCode.selectOption(input.testCode);
    await this.priority.selectOption(input.priority);
  }

  async submit() {
    await this.submitButton.click();
  }

  rowFor(id: string) {
    return this.ordersTable.getByRole('row').filter({ hasText: id });
  }
}
