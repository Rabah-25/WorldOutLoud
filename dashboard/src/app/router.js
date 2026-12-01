import { useEffect, useRef } from "react";
import { matchPath, useLocation, useNavigate } from "react-router";

const paths = ["/overview", "/live-vision", "/visual-memory", "/assistant", "/history", "/settings"];
const match = (path, pathname) => matchPath({ path, caseSensitive: true }, pathname);

export function readRoute(pathname) {
  const anchor = (match("/visual-memory/:anchor", pathname) || match("/:anchor", pathname))?.params.anchor;
  if (anchor?.startsWith("observation-")) {
    try {
      return { page: 2, observation: decodeURIComponent(anchor) };
    } catch {
      return { page: 2, observation: anchor };
    }
  }
  return { page: Math.max(0, paths.findIndex((path) => match(path, pathname))), observation: null };
}

export const observationPath = (id) => "/visual-memory/observation-" + encodeURIComponent(id);

export function useDashboardRoute() {
  const { key, pathname } = useLocation();
  const navigate = useNavigate();
  const { page, observation } = readRoute(pathname);
  const locationId = key + pathname;
  const previous = useRef(locationId);
  useEffect(() => {
    if (previous.current !== locationId && !observation)
      document.querySelector("main h1")?.focus();
    previous.current = locationId;
  }, [locationId, observation]);
  return {
    page,
    observation,
    go(nextPage) {
      if (pathname !== paths[nextPage]) navigate(paths[nextPage]);
    },
  };
}
