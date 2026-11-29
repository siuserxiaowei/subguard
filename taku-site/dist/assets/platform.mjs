import { createTakuSitesClient } from '/taku-sites-sdk.mjs';

export const takuClient = globalThis.__TAKU_TEST_CLIENT__ ?? createTakuSitesClient();

export async function submitScamTip({ name, email, message, requestId }) {
  return takuClient.storage.submissions.create(
    { name, email, message },
    { requestId }
  );
}
