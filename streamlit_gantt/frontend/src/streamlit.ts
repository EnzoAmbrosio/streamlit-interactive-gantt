import { useEffect, useState } from "react";
import type { StreamlitTheme } from "./types";

interface StreamlitRenderEvent<T> {
  args: T;
  disabled: boolean;
  theme?: StreamlitTheme;
}

function sendMessageToStreamlit(type: string, data: Record<string, unknown> = {}): void {
  window.parent.postMessage(
    {
      isStreamlitMessage: true,
      type,
      ...data,
    },
    "*"
  );
}

export function setComponentReady(): void {
  sendMessageToStreamlit("streamlit:componentReady", { apiVersion: 1 });
}

export function setFrameHeight(height?: number): void {
  const targetHeight =
    typeof height === "number" ? Math.ceil(height) : Math.ceil(document.body.scrollHeight);
  sendMessageToStreamlit("streamlit:setFrameHeight", { height: targetHeight });
}

export function setComponentValue(value: unknown): void {
  sendMessageToStreamlit("streamlit:setComponentValue", {
    value,
    dataType: "json",
  });
}

export function useStreamlitRender<T>(): StreamlitRenderEvent<T> | null {
  const [renderData, setRenderData] = useState<StreamlitRenderEvent<T> | null>(null);

  useEffect(() => {
    const handleMessage = (event: MessageEvent) => {
      const data = event.data;
      if (!data || data.type !== "streamlit:render") {
        return;
      }
      setRenderData({
        args: data.args as T,
        disabled: Boolean(data.disabled),
        theme: data.theme as StreamlitTheme | undefined,
      });
    };

    window.addEventListener("message", handleMessage);
    setComponentReady();

    return () => {
      window.removeEventListener("message", handleMessage);
    };
  }, []);

  return renderData;
}
