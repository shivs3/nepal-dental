/** Asks the browser for a position, only when a visitor presses a button. Rounded to about 100 m. */
export function currentPosition(): Promise<{ lat: string; lng: string } | { error: string }> {
  return new Promise((resolve) => {
    if (!navigator.geolocation) {
      resolve({ error: 'Your browser cannot share a location. Type your city or area instead.' });
      return;
    }
    navigator.geolocation.getCurrentPosition(
      ({ coords }) => resolve({ lat: coords.latitude.toFixed(3), lng: coords.longitude.toFixed(3) }),
      (error) => resolve({
        error: error.code === error.PERMISSION_DENIED
          ? 'Location is not allowed. Type your city or area instead.'
          : 'We could not find your location. Type your city or area instead.',
      }),
      { timeout: 10_000, maximumAge: 300_000 },
    );
  });
}
