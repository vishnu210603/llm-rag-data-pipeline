
"use client";

import {
  useState,
  useEffect,
  useMemo,
  useRef,
  useId,
  useCallback,
} from "react";

import { createPortal } from "react-dom";

import {
  MapPin,
  Globe,
  Search,
  ChevronDown,
  Check,
  LoaderCircle,
  RefreshCw,
} from "lucide-react";

import {
  managedRequest,
} from "../../../lib/request-manager";

interface CitySelectorProps {
  city: string;
  onChange: (value: string) => void;
}

interface CitiesResponse {
  status: string;
  total_cities: number;
  cities: string[];
}

interface DropdownPosition {
  top: number;
  left: number;
  width: number;
  maxHeight: number;
}

export default function CitySelector({
  city,
  onChange,
}: CitySelectorProps) {
  const id = useId();

  const [cities, setCities] = useState<string[]>([]);
  const [open, setOpen] = useState(false);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(false);
  const [loaded, setLoaded] = useState(false);
  const [error, setError] = useState("");
  const [activeIndex, setActiveIndex] = useState(0);

  const [position, setPosition] =
    useState<DropdownPosition | null>(null);

  const triggerRef = useRef<HTMLButtonElement>(null);
  const dropdownRef = useRef<HTMLDivElement>(null);
  const searchRef = useRef<HTMLInputElement>(null);
  const listRef = useRef<HTMLDivElement>(null);

  const selectedCity =
    city === "All cities" ? "" : city;

  const loadCities = useCallback(
    async (force = false) => {
      setLoading(true);
      setError("");

      try {
        const result =
          await managedRequest<CitiesResponse>(
            "cities",
            undefined,
            { force }
          );

        if (
          result.status !== "success" ||
          !Array.isArray(result.cities)
        ) {
          throw new Error("City list unavailable");
        }

        const uniqueCities = Array.from(
          new Set(
            result.cities
              .filter(
                item =>
                  typeof item === "string" &&
                  item.trim().length > 0
              )
              .map(item => item.trim())
          )
        ).sort((a, b) => a.localeCompare(b));

        setCities(uniqueCities);
        setLoaded(true);

      } catch {
        setError("Unable to load cities.");

      } finally {
        setLoading(false);
      }
    },
    []
  );

  const filteredCities = useMemo(() => {
    const query = search.trim().toLowerCase();

    if (!query) return ["", ...cities];

    const matches = cities.filter(item =>
      item.toLowerCase().includes(query)
    );

    if ("all cities".includes(query)) {
      return ["", ...matches];
    }

    return matches;
  }, [cities, search]);

  const updatePosition = useCallback(() => {
    const trigger = triggerRef.current;

    if (!trigger) return;

    const rect = trigger.getBoundingClientRect();

    const margin = 12;
    const gap = 6;

    const width = Math.min(
      Math.max(rect.width, 280),
      window.innerWidth - margin * 2
    );

    const below =
      window.innerHeight - rect.bottom - margin - gap;

    const above = rect.top - margin - gap;

    const openAbove = below < 260 && above > below;

    const maxHeight = Math.max(
      0,
      Math.min(360, openAbove ? above : below)
    );

    setPosition({
      top: openAbove
        ? Math.max(margin, rect.top - gap - maxHeight)
        : rect.bottom + gap,

      left: Math.max(
        margin,
        Math.min(
          rect.left,
          window.innerWidth - width - margin
        )
      ),

      width,
      maxHeight,
    });
  }, []);

  function closeDropdown(restoreFocus = false) {
    setOpen(false);
    setSearch("");

    if (restoreFocus) {
      triggerRef.current?.focus();
    }
  }

  function selectCity(value: string) {
    onChange(value);
    closeDropdown(true);
  }

  function toggleDropdown() {
    if (open) {
      closeDropdown();
      return;
    }

    setSearch("");
    setActiveIndex(0);
    updatePosition();
    setOpen(true);
  }

  useEffect(() => {
    if (open && !loaded && !loading && !error) {
      void loadCities();
    }
  }, [open, loaded, loading, error, loadCities]);

  useEffect(() => {
    if (!open) return;

    searchRef.current?.focus();

    function handleOutside(event: PointerEvent) {
      const target = event.target as Node;

      if (
        !triggerRef.current?.contains(target) &&
        !dropdownRef.current?.contains(target)
      ) {
        setOpen(false);
        setSearch("");
      }
    }

    document.addEventListener(
      "pointerdown",
      handleOutside
    );

    window.addEventListener(
      "resize",
      updatePosition
    );

    window.addEventListener(
      "scroll",
      updatePosition,
      true
    );

    return () => {
      document.removeEventListener(
        "pointerdown",
        handleOutside
      );

      window.removeEventListener(
        "resize",
        updatePosition
      );

      window.removeEventListener(
        "scroll",
        updatePosition,
        true
      );
    };
  }, [open, updatePosition]);

  useEffect(() => {
    if (!open) return;

    const option = listRef.current?.querySelector(
      `[data-index="${activeIndex}"]`
    );

    option?.scrollIntoView({
      block: "nearest",
    });
  }, [activeIndex, open]);

  return (
    <div className="v2-field acs-field">
      <label id={`${id}-label`}>
        City
      </label>

      <button
        ref={triggerRef}
        type="button"
        className={`acs-trigger ${open ? "acs-open" : ""}`}
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-labelledby={`${id}-label ${id}-value`}
        onClick={toggleDropdown}
        onKeyDown={event => {
          if (event.key === "ArrowDown") {
            event.preventDefault();

            if (!open) toggleDropdown();
          }

          if (event.key === "Escape") {
            closeDropdown(true);
          }
        }}
      >
        {selectedCity ? (
          <MapPin size={16} />
        ) : (
          <Globe size={16} />
        )}

        <span id={`${id}-value`} className="acs-value">
          {selectedCity || "All cities"}
        </span>

        <ChevronDown
          size={15}
          className={`acs-chevron ${open ? "acs-rotate" : ""}`}
        />
      </button>

      {open &&
        position &&
        typeof document !== "undefined" &&
        createPortal(
          <div
            ref={dropdownRef}
            className="acs-dropdown"
            style={{
              top: position.top,
              left: position.left,
              width: position.width,
              maxHeight: position.maxHeight,
            }}
            onKeyDown={event => {
              if (event.key === "Escape") {
                event.preventDefault();
                closeDropdown(true);
              }

              if (event.key === "Tab") {
                closeDropdown(true);
              }
            }}
          >
            <div className="acs-search">
              <Search size={16} />

              <input
                ref={searchRef}
                role="combobox"
                aria-label="Search cities"
                aria-expanded={true}
                aria-controls={`${id}-list`}
                aria-autocomplete="list"
                aria-activedescendant={
                  filteredCities.length > 0
                    ? `${id}-option-${activeIndex}`
                    : undefined
                }
                placeholder="Search cities..."
                value={search}
                autoComplete="off"
                onChange={event => {
                  setSearch(event.target.value);
                  setActiveIndex(0);
                }}
                onKeyDown={event => {
                  if (event.key === "ArrowDown") {
                    event.preventDefault();

                    setActiveIndex(index =>
                      Math.min(
                        index + 1,
                        Math.max(0, filteredCities.length - 1)
                      )
                    );
                  }

                  if (event.key === "ArrowUp") {
                    event.preventDefault();

                    setActiveIndex(index =>
                      Math.max(0, index - 1)
                    );
                  }

                  if (
                    event.key === "Enter" &&
                    filteredCities[activeIndex] !== undefined
                  ) {
                    event.preventDefault();

                    selectCity(
                      filteredCities[activeIndex]
                    );
                  }
                }}
              />
            </div>

            <div
              ref={listRef}
              id={`${id}-list`}
              role="listbox"
              aria-label="Available cities"
              className="acs-options"
            >
              {filteredCities.map((item, index) => {
                const selected = selectedCity === item;

                return (
                  <div
                    key={item || "__all__"}
                    id={`${id}-option-${index}`}
                    role="option"
                    aria-selected={selected}
                    data-index={index}
                    className={[
                      "acs-option",
                      selected ? "acs-selected" : "",
                      activeIndex === index
                        ? "acs-active"
                        : "",
                    ].join(" ")}
                    onMouseEnter={() =>
                      setActiveIndex(index)
                    }
                    onMouseDown={event =>
                      event.preventDefault()
                    }
                    onClick={() => selectCity(item)}
                  >
                    {item ? (
                      <MapPin size={15} />
                    ) : (
                      <Globe size={15} />
                    )}

                    <span>{item || "All cities"}</span>

                    {selected && (
                      <Check
                        size={16}
                        className="acs-check"
                      />
                    )}
                  </div>
                );
              })}

              {loading && (
                <div className="acs-state" role="status">
                  <LoaderCircle
                    size={17}
                    className="acs-spin"
                  />
                  Loading cities...
                </div>
              )}

              {error && (
                <div className="acs-error">
                  <span>{error}</span>

                  <button
                    type="button"
                    onClick={() => void loadCities(true)}
                  >
                    <RefreshCw size={13} />
                    Retry
                  </button>
                </div>
              )}

              {!loading &&
                !error &&
                loaded &&
                filteredCities.length === 0 && (
                  <div className="acs-state">
                    No matching cities found.
                  </div>
                )}
            </div>

            <div className="acs-footer">
              <span>
                {loaded
                  ? `${cities.length} cities available`
                  : "City directory"}
              </span>

              {loaded && search && (
                <span>
                  {filteredCities.filter(Boolean).length}
                  {" matches"}
                </span>
              )}
            </div>
          </div>,
          document.body
        )}
    </div>
  );
}
