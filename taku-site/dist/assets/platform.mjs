import { createTakuSitesClient } from '/taku-sites-sdk.mjs';

export const MANIFEST_SCOPES = [
  'profile.basic',
  'integration.serpapi.read',
  'storage.submissions.write',
];

export const takuClient = globalThis.__TAKU_TEST_CLIENT__ ?? createTakuSitesClient();

export async function getTakuSession() {
  return takuClient.auth.getSession();
}

export async function signInTaku() {
  return takuClient.auth.signIn({
    scopes: MANIFEST_SCOPES,
    returnTo: window.location.pathname + window.location.search,
  });
}

export async function signOutTaku() {
  return takuClient.auth.signOut();
}

export async function searchScamExposureViaTaku(query) {
  return takuClient.integration.call('serpapi', 'search', {
    q: query,
    engine: 'google',
  });
}

export async function submitScamTip({ name, email, message, requestId }) {
  return takuClient.storage.submissions.create(
    { name, email, message },
    { requestId }
  );
}
