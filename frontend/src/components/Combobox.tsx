import { useId, useState } from "react";

export interface Option {
  id: number;
  label: string;
  hint: string;
}

/** Odstraní diakritiku a velikost písmen: "Káča" -> "kaca". */
const fold = (text: string) =>
  text
    .normalize("NFD")
    .replace(/\p{Diacritic}/gu, "")
    .toLowerCase();

/** Pole s našeptávačem. Ovládá se myší, dotykem i šipkami a Enterem. */
export function Combobox({
  label,
  placeholder,
  options,
  onSelect,
}: {
  label: string;
  placeholder: string;
  options: Option[];
  onSelect: (id: number) => void;
}) {
  const listId = useId();
  const [text, setText] = useState("");
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(0);

  const words = fold(text).split(/\s+/).filter(Boolean);
  const found = options
    .filter((o) => words.every((word) => fold(`${o.label} ${o.hint}`).includes(word)))
    .slice(0, 8);

  const choose = (option: Option | undefined) => {
    if (!option) return;
    onSelect(option.id);
    setText("");
    setActive(0);
    setOpen(false);
  };

  return (
    <div className="combobox">
      <input
        role="combobox"
        aria-label={label}
        aria-expanded={open}
        aria-controls={listId}
        aria-activedescendant={open && found[active] ? `${listId}-${active}` : undefined}
        autoComplete="off"
        placeholder={placeholder}
        value={text}
        onChange={(event) => {
          setText(event.target.value);
          setActive(0);
          setOpen(true);
        }}
        onFocus={() => setOpen(true)}
        onBlur={() => setOpen(false)}
        onKeyDown={(event) => {
          if (event.key === "ArrowDown") {
            event.preventDefault();
            setOpen(true);
            setActive((i) => Math.min(i + 1, found.length - 1));
          } else if (event.key === "ArrowUp") {
            event.preventDefault();
            setActive((i) => Math.max(i - 1, 0));
          } else if (event.key === "Enter") {
            event.preventDefault(); // Enter vybírá, neodesílá formulář
            if (open) choose(found[active]);
          } else if (event.key === "Escape") {
            setOpen(false);
          }
        }}
      />
      {open && (
        <ul id={listId} role="listbox" aria-label={label}>
          {found.map((option, index) => (
            <li
              key={option.id}
              id={`${listId}-${index}`}
              role="option"
              aria-selected={index === active}
              // mousedown by poli sebral fokus a seznam by se zavřel dřív, než se vybere
              onMouseDown={(event) => event.preventDefault()}
              onClick={() => choose(option)}
              onMouseEnter={() => setActive(index)}
            >
              <span>{option.label}</span>
              <small>{option.hint}</small>
            </li>
          ))}
          {found.length === 0 && <li className="muted">Nic takového tu není.</li>}
        </ul>
      )}
    </div>
  );
}
