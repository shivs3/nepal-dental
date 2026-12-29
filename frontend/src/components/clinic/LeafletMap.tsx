'use client';

import { useEffect, useRef, useState } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import { MAP_TILE_URL } from '@/lib/config';

export type Pin = { slug: string; name: string; latitude: number; longitude: number; detail?: string };

const icon = L.divIcon({
  className: '',
  html: '<svg width="28" height="38" viewBox="0 0 28 38"><path d="M14 0a14 14 0 0 0-14 14c0 10 14 24 14 24s14-14 14-24A14 14 0 0 0 14 0z" fill="#047857" stroke="#fff" stroke-width="1.5"/><circle cx="14" cy="14" r="5" fill="#fff"/></svg>',
  iconSize: [28, 38], iconAnchor: [14, 38], popupAnchor: [0, -34],
});

export default function LeafletMap({ pins, onSearchArea }: {
  pins: Pin[]; onSearchArea?: (lat: string, lng: string, radius: number) => void;
}) {
  const holder = useRef<HTMLDivElement>(null);
  const map = useRef<L.Map | null>(null);
  const layer = useRef<L.LayerGroup | null>(null);
  const [moved, setMoved] = useState(false);

  useEffect(() => {
    if (!holder.current) return;
    const created = L.map(holder.current, { scrollWheelZoom: false }).setView([28.2, 84.1], 7);
    L.tileLayer(MAP_TILE_URL, {
      maxZoom: 19,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>',
    }).addTo(created);
    created.on('dragend', () => setMoved(true));
    created.on('zoomend', () => { if (created.getContainer().contains(document.activeElement)) setMoved(true); });
    layer.current = L.layerGroup().addTo(created);
    map.current = created;
    return () => { created.remove(); map.current = null; };
  }, []);

  useEffect(() => {
    if (!map.current || !layer.current) return;
    layer.current.clearLayers();
    pins.forEach((pin) => {
      // Built as elements, so a clinic's name is always treated as text.
      const popup = document.createElement('div');
      const link = document.createElement('a');
      link.href = `/clinics/${pin.slug}`;
      link.textContent = pin.name;
      popup.append(link);
      if (pin.detail) {
        const detail = document.createElement('p');
        detail.textContent = pin.detail;
        popup.append(detail);
      }
      L.marker([pin.latitude, pin.longitude], { icon, title: pin.name, alt: pin.name }).bindPopup(popup).addTo(layer.current!);
    });
    if (pins.length === 1) map.current.setView([pins[0].latitude, pins[0].longitude], 16);
    else if (pins.length > 1) map.current.fitBounds(L.latLngBounds(pins.map((pin) => [pin.latitude, pin.longitude])), { padding: [40, 40], maxZoom: 15 });
    setMoved(false);
  }, [pins]);

  const searchHere = () => {
    if (!map.current || !onSearchArea) return;
    const center = map.current.getCenter();
    const radius = Math.min(100, Math.max(1, Math.ceil(center.distanceTo(map.current.getBounds().getNorthEast()) / 1000)));
    onSearchArea(center.lat.toFixed(3), center.lng.toFixed(3), radius);
  };

  return (
    <div className="relative isolate h-full w-full overflow-hidden rounded-2xl border border-gray-200">
      <div ref={holder} className="h-full w-full" />
      {moved && onSearchArea && (
        <button type="button" onClick={searchHere} className="absolute left-1/2 top-3 z-[1000] -translate-x-1/2 rounded-full bg-primary-700 px-4 py-2 text-sm font-semibold text-white shadow-lg">
          Search this area
        </button>
      )}
    </div>
  );
}
