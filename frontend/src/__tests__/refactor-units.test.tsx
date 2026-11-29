import { act, fireEvent, render, renderHook, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { NumberField, SelectField } from "../components/ProfileFormFields";
import { useLocationSearch } from "../hooks/useLocationSearch";
import { PANEL_SURFACE, themed } from "../utils/theme";

describe("themed()", () => {
  it("prefers severe over dark over light", () => {
    expect(themed(PANEL_SURFACE, { darkMode: true, severeMode: true })).toBe(PANEL_SURFACE.severe);
    expect(themed(PANEL_SURFACE, { darkMode: true, severeMode: false })).toBe(PANEL_SURFACE.dark);
    expect(themed(PANEL_SURFACE, { darkMode: false, severeMode: false })).toBe(PANEL_SURFACE.light);
  });
});

describe("NumberField", () => {
  it("clamps out-of-range and empty input into [min, max]", () => {
    const onChange = vi.fn();
    render(
      <NumberField
        id="n"
        label="Size"
        value={4}
        min={1}
        max={25}
        fallback={1}
        inputClass=""
        onChange={onChange}
      />
    );
    const input = screen.getByLabelText("Size");
    fireEvent.change(input, { target: { value: "99" } });
    fireEvent.change(input, { target: { value: "-3" } });
    fireEvent.change(input, { target: { value: "" } });
    expect(onChange.mock.calls.map((c: unknown[]) => c[0])).toEqual([25, 1, 1]);
  });
});

describe("SelectField", () => {
  it("emits only values from the closed option set", () => {
    const onChange = vi.fn();
    render(
      <SelectField
        id="s"
        label="Fuel"
        value="lpg"
        options={[
          { value: "lpg", label: "LPG" },
          { value: "biomass", label: "Biomass" },
        ]}
        inputClass=""
        onChange={onChange}
      />
    );
    fireEvent.change(screen.getByLabelText("Fuel"), { target: { value: "biomass" } });
    expect(onChange).toHaveBeenCalledWith("biomass");
  });
});

describe("useLocationSearch", () => {
  it("rounds granted GPS to 2 decimals and reports a declined permission", () => {
    const onSelect = vi.fn();
    const getCurrentPosition = vi
      .fn()
      .mockImplementationOnce((ok: PositionCallback) =>
        ok({ coords: { latitude: 28.613949, longitude: 77.209021 } } as GeolocationPosition)
      )
      .mockImplementationOnce((_ok: PositionCallback, fail: PositionErrorCallback) =>
        fail({ code: 1 } as GeolocationPositionError)
      );
    Object.defineProperty(navigator, "geolocation", {
      configurable: true,
      value: { getCurrentPosition },
    });

    const { result } = renderHook(() => useLocationSearch("Delhi", onSelect));
    act(() => result.current.requestGeolocation());
    expect(onSelect).toHaveBeenCalledWith({ city: "Delhi", lat: 28.61, lon: 77.21 });

    act(() => result.current.requestGeolocation());
    expect(result.current.geoStatus).toMatch(/declined/i);
    expect(onSelect).toHaveBeenCalledTimes(1);
  });
});
