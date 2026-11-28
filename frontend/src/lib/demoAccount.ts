// Challenge requirement: the submission entry must not have a login wall, so
// the landing page Test product button signs into this seeded demo account.
// These credentials are public demo data, not private secrets: the backend seed
// creates the same account so visitors can open the product immediately.
export const DEMO_ACCOUNT = {
  email: "demo@airvana.app",
  password: "Airvana123",
} as const;
