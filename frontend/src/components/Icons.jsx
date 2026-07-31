const paths = {
  dashboard: (
    <>
      <rect x="3" y="3" width="7" height="7" rx="2" />
      <rect x="14" y="3" width="7" height="7" rx="2" />
      <rect x="3" y="14" width="7" height="7" rx="2" />
      <rect x="14" y="14" width="7" height="7" rx="2" />
    </>
  ),
  leaf: (
    <>
      <path d="M20 4c-8 0-14 4-14 10 0 3 2 6 6 6 6 0 9-7 8-16Z" />
      <path d="M4 21c2-6 6-10 12-13" />
    </>
  ),
  cross: (
    <>
      <path d="M12 20V8" />
      <path d="M8 12h8" />
      <path d="M5 5c3 0 5 2 5 5-3 0-5-2-5-5Z" />
      <path d="M19 5c-3 0-5 2-5 5 3 0 5-2 5-5Z" />
    </>
  ),
  tray: (
    <>
      <path d="M3 8h18l-2 11H5L3 8Z" />
      <path d="M8 8V5h8v3" />
      <path d="M8 13h.01M12 13h.01M16 13h.01" />
    </>
  ),
  specimen: (
    <>
      <path d="M12 22V10" />
      <path d="M12 16c-5 0-7-3-7-7 4 0 7 2 7 7Z" />
      <path d="M12 12c4 0 7-3 7-7-4 0-7 2-7 7Z" />
      <path d="M6 22h12" />
    </>
  ),
  book: (
    <>
      <path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20V4H6.5A2.5 2.5 0 0 0 4 6.5v13Z" />
      <path d="M8 8h8M8 12h6" />
    </>
  ),
  users: (
    <>
      <path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2" />
      <circle cx="9" cy="7" r="4" />
      <path d="M22 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75" />
    </>
  ),
  history: (
    <>
      <path d="M3 12a9 9 0 1 0 3-6.7L3 8" />
      <path d="M3 3v5h5M12 7v5l3 2" />
    </>
  ),
  search: <><circle cx="11" cy="11" r="7" /><path d="m20 20-4-4" /></>,
  plus: <><path d="M12 5v14M5 12h14" /></>,
  close: <><path d="m6 6 12 12M18 6 6 18" /></>,
  menu: <><path d="M4 7h16M4 12h16M4 17h16" /></>,
  logout: <><path d="M10 17l5-5-5-5M15 12H3" /><path d="M14 3h5a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-5" /></>,
  arrow: <><path d="m9 18 6-6-6-6" /></>,
  seed: <><path d="M12 21c0-8 4-13 9-16-1 8-4 13-9 16Z" /><path d="M12 21C12 13 8 9 3 7c0 7 3 12 9 14Z" /></>,
};

export function Icon({ name, size = 20, className = "" }) {
  return (
    <svg
      className={className}
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      {paths[name]}
    </svg>
  );
}

export function OrchidMark({ size = 42 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 48 48" aria-hidden="true">
      <path d="M24 26c-6-1-13-6-11-12 1-4 6-3 11 5 5-8 10-9 11-5 2 6-5 11-11 12Z" fill="#df806c" />
      <path d="M22 23C12 25 7 31 11 35c4 4 10-1 13-8 3 7 9 12 13 8 4-4-1-10-11-12" fill="#efab92" />
      <circle cx="24" cy="25" r="4" fill="#f2d18b" />
      <path d="M24 29v13M24 36c-5-1-8-4-9-8M24 39c4-1 7-4 8-8" fill="none" stroke="#7a9d79" strokeWidth="2" strokeLinecap="round" />
    </svg>
  );
}

export function AmoMark({ size = 48, className = "" }) {
  return (
    <img
      className={`amo-mark ${className}`}
      src="/assets/logo-amo-marca.png"
      width={size}
      height={size}
      alt=""
      aria-hidden="true"
    />
  );
}

export function AmoLogo({ className = "" }) {
  return (
    <img
      className={`amo-logo ${className}`}
      src="/assets/logo-amo-completo.png"
      alt="Orquideario Miguel Ángel Soto, Facultad de Ciencias UNAM"
    />
  );
}
