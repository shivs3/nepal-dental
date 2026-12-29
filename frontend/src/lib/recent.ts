/** Recent searches, kept only in this browser. */
const KEY = 'nepaldental-recent-searches';
const OFF = 'nepaldental-recent-off';

export function recentIsOff(): boolean {
  return localStorage.getItem(OFF) === '1';
}

export function readRecent(): string[] {
  try {
    const value = JSON.parse(localStorage.getItem(KEY) ?? '[]');
    return Array.isArray(value) ? value.filter((item) => typeof item === 'string').slice(0, 5) : [];
  } catch {
    return [];
  }
}

export function addRecent(text: string) {
  if (recentIsOff()) return;
  localStorage.setItem(KEY, JSON.stringify([text, ...readRecent().filter((item) => item !== text)].slice(0, 5)));
}

export function clearRecent() {
  localStorage.removeItem(KEY);
}

export function setRecentOff(off: boolean) {
  if (off) {
    localStorage.setItem(OFF, '1');
    clearRecent();
  } else {
    localStorage.removeItem(OFF);
  }
}
