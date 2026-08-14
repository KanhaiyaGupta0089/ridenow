import { useEffect, useRef, useState } from "react";
import { searchAddress, type GeocodeResult } from "../api/geocoding";

interface Props {
  placeholder: string;
  value: string;
  onChange: (value: string) => void;
  onSelect: (result: GeocodeResult) => void;
}

export default function AddressSearchInput({ placeholder, value, onChange, onSelect }: Props) {
  const [suggestions, setSuggestions] = useState<GeocodeResult[]>([]);
  const [open, setOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const debounceRef = useRef<number | null>(null);
  const containerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    function handleClickOutside(e: MouseEvent) {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    }
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  function handleInputChange(newValue: string) {
    onChange(newValue);
    setOpen(true);

    if (debounceRef.current) window.clearTimeout(debounceRef.current);
    debounceRef.current = window.setTimeout(async () => {
      setLoading(true);
      const results = await searchAddress(newValue);
      setSuggestions(results);
      setLoading(false);
    }, 400);
  }

  function handleSelect(result: GeocodeResult) {
    onSelect(result);
    onChange(result.displayName);
    setSuggestions([]);
    setOpen(false);
  }

  return (
    <div className="address-search" ref={containerRef}>
      <input
        type="text"
        placeholder={placeholder}
        value={value}
        onChange={(e) => handleInputChange(e.target.value)}
        onFocus={() => setOpen(true)}
      />
      {open && (loading || suggestions.length > 0) && (
        <ul className="address-suggestions">
          {loading && <li className="address-suggestion-loading">Searching…</li>}
          {!loading &&
            suggestions.map((s, i) => (
              <li key={i} onClick={() => handleSelect(s)}>
                {s.displayName}
              </li>
            ))}
        </ul>
      )}
    </div>
  );
}
