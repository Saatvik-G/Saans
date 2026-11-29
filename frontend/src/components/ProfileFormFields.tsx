import React from "react";
import { FIELD_LABEL } from "../utils/theme";

interface NumberFieldProps {
  id: string;
  label: string;
  value: number;
  min: number;
  max: number;
  step?: number;
  fallback: number;
  inputClass: string;
  onChange: (value: number) => void;
}

/** Labelled numeric input that clamps the value into [min, max]. */
export const NumberField: React.FC<NumberFieldProps> = ({
  id,
  label,
  value,
  min,
  max,
  step,
  fallback,
  inputClass,
  onChange,
}) => (
  <div>
    <label htmlFor={id} className={FIELD_LABEL}>
      {label}
    </label>
    <input
      id={id}
      type="number"
      min={min}
      max={max}
      step={step}
      value={value}
      onChange={(e) => onChange(Math.max(min, Math.min(max, Number(e.target.value) || fallback)))}
      className={inputClass}
    />
  </div>
);

export interface SelectOption<T extends string> {
  value: T;
  label: string;
}

interface SelectFieldProps<T extends string> {
  id: string;
  label: string;
  value: T;
  options: ReadonlyArray<SelectOption<T>>;
  inputClass: string;
  onChange: (value: T) => void;
}

/** Labelled select restricted to a closed set of string values. */
export function SelectField<T extends string>({
  id,
  label,
  value,
  options,
  inputClass,
  onChange,
}: SelectFieldProps<T>): React.ReactElement {
  return (
    <div>
      <label htmlFor={id} className={FIELD_LABEL}>
        {label}
      </label>
      <select
        id={id}
        value={value}
        onChange={(e) => {
          const match = options.find((o) => o.value === e.target.value);
          if (match) onChange(match.value);
        }}
        className={inputClass}
      >
        {options.map((o) => (
          <option key={o.value} value={o.value}>
            {o.label}
          </option>
        ))}
      </select>
    </div>
  );
}
