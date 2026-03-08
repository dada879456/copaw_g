import {
  AgentScopeRuntimeWebUI,
  IAgentScopeRuntimeWebUIOptions,
} from "@agentscope-ai/chat";
import { useMemo, useState } from "react";
import { Modal, Button, Result } from "antd";
import { ExclamationCircleOutlined, SettingOutlined } from "@ant-design/icons";
import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router-dom";
import sessionApi from "./sessionApi";
import { useLocalStorageState } from "ahooks";
import defaultConfig, { DefaultConfig } from "./OptionsPanel/defaultConfig";
import Weather from "./Weather";
import { getApiUrl, getApiToken } from "../../api/config";
import { providerApi } from "../../api/modules/provider";
import "./index.module.less";

interface CustomWindow extends Window {
  currentSessionId?: string;
  currentUserId?: string;
  currentChannel?: string;
}

declare const window: CustomWindow;

type OptionsConfig = DefaultConfig;

export default function ChatPage() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [showModelPrompt, setShowModelPrompt] = useState(false);
  const [optionsConfig] = useLocalStorageState<OptionsConfig>(
    "agent-scope-runtime-webui-options",
    {
      defaultValue: defaultConfig,
      listenStorageChange: true,
    },
  );

  const handleConfigureModel = () => {
    setShowModelPrompt(false);
    navigate("/models");
  };

  const handleSkipConfiguration = () => {
    setShowModelPrompt(false);
  };

  const options = useMemo(() => {
    const handleModelError = () => {
      setShowModelPrompt(true);
      return new Response(
        JSON.stringify({
          error: "Model not configured",
          message: "Please configure a model first",
        }),
        {
          status: 400,
          headers: { "Content-Type": "application/json" },
        },
      );
    };

    const customFetch = async (data: {
      input: any[];
      biz_params?: any;
      signal?: AbortSignal;
    }): Promise<Response> => {
      try {
        const activeModels = await providerApi.getActiveModels();

        if (
          !activeModels?.active_llm?.provider_id ||
          !activeModels?.active_llm?.model
        ) {
          return handleModelError();
        }
      } catch (error) {
        console.error("Failed to check model configuration:", error);
        return handleModelError();
      }

      const { input, biz_params } = data;

      const lastMessage = input[input.length - 1];
      const session = lastMessage?.session || {};

      const session_id = window.currentSessionId || session?.session_id || "";
      const user_id = window.currentUserId || session?.user_id || "default";
      const channel = window.currentChannel || session?.channel || "console";

      // 处理消息内容，支持图片附件
      let processedInput = input.slice(-1);
      if (lastMessage?.attachments?.length > 0) {
        const textContent = lastMessage.content?.[0];
        const text = textContent?.text || "";

        // 构建包含图片的内容块
        const contentBlocks: any[] = [];

        // 添加文本内容（如果有）
        if (text) {
          contentBlocks.push({
            type: "text",
            text: text,
          });
        }

        // 添加图片内容
        let hasValidImage = false;
        for (const attachment of lastMessage.attachments) {
          const url = attachment.url;
          if (url && (url.startsWith("blob:") || url.startsWith("data:"))) {
            // 将 Blob URL 或 data: URL 转为 base64
            try {
              let base64: string;
              let mediaType: string;

              if (url.startsWith("data:")) {
                // data: URL 格式
                const match = url.match(/^data:([^;]+);base64,(.+)$/);
                if (match) {
                  mediaType = match[1];
                  base64 = match[2];
                } else {
                  continue;
                }
              } else {
                // blob: URL，需要 fetch
                const response = await fetch(url);
                const blob = await response.blob();
                mediaType = blob.type || "image/png";

                base64 = await new Promise<string>((resolve, reject) => {
                  const reader = new FileReader();
                  reader.onloadend = () => {
                    const result = reader.result as string;
                    const base64Data = result.split(",")[1];
                    resolve(base64Data);
                  };
                  reader.onerror = reject;
                  reader.readAsDataURL(blob);
                });
              }

              contentBlocks.push({
                type: "image",
                source: {
                  type: "base64",
                  media_type: mediaType,
                  data: base64,
                },
              });
              hasValidImage = true;
            } catch (e) {
              console.error("Failed to convert image to base64:", e);
            }
          }
        }

        // 只有当有内容时才替换
        if (hasValidImage || text) {
          processedInput = [
            {
              ...lastMessage,
              content: contentBlocks,
            },
          ];
        }
      }

      const requestBody = {
        input: processedInput,
        session_id,
        user_id,
        channel,
        stream: true,
        ...biz_params,
      };

      const headers: HeadersInit = {
        "Content-Type": "application/json",
      };

      const token = getApiToken();
      if (token) {
        (headers as Record<string, string>).Authorization = `Bearer ${token}`;
      }

      const url = optionsConfig?.api?.baseURL || getApiUrl("/agent/process");
      return fetch(url, {
        method: "POST",
        headers,
        body: JSON.stringify(requestBody),
        signal: data.signal,
      });
    };

    return {
      ...optionsConfig,
      session: {
        multiple: true,
        api: sessionApi,
      },
      sender: {
        ...optionsConfig.sender,
        // 启用图片/附件上传功能
        attachments: optionsConfig.sender.attachments
          ? {
              customRequest(options: any) {
                const file = options.file as File;

                // 将文件直接转为 base64
                const reader = new FileReader();
                reader.onload = () => {
                  const result = reader.result as string;
                  // 提取 base64 数据（去掉 data:xxx;base64, 前缀）
                  const base64Data = result.split(",")[1];

                  // 使用 data URL 格式，这样可以被后端识别
                  // 注意：后端需要支持 data: URL 或者 base64 格式
                  options.onProgress({ percent: 100 });
                  options.onSuccess({
                    url: result, // 完整 data URL
                    name: file.name,
                    mimeType: file.type,
                    base64: base64Data,
                  });
                };
                reader.onerror = () => {
                  options.onError(new Error("Failed to read file"));
                };
                reader.readAsDataURL(file);
              },
            }
          : undefined,
      },
      theme: {
        ...optionsConfig.theme,
      },
      api: {
        ...optionsConfig.api,
        fetch: customFetch,
        cancel(data: { session_id: string }) {
          console.log(data);
        },
      },
      customToolRenderConfig: {
        "weather search mock": Weather,
      },
    } as unknown as IAgentScopeRuntimeWebUIOptions;
  }, [optionsConfig]);

  return (
    <div style={{ height: "100%", width: "100%" }}>
      <AgentScopeRuntimeWebUI options={options} />

      <Modal open={showModelPrompt} closable={false} footer={null} width={480}>
        <Result
          icon={<ExclamationCircleOutlined style={{ color: "#faad14" }} />}
          title={t("modelConfig.promptTitle")}
          subTitle={t("modelConfig.promptMessage")}
          extra={[
            <Button key="skip" onClick={handleSkipConfiguration}>
              {t("modelConfig.skipButton")}
            </Button>,
            <Button
              key="configure"
              type="primary"
              icon={<SettingOutlined />}
              onClick={handleConfigureModel}
            >
              {t("modelConfig.configureButton")}
            </Button>,
          ]}
        />
      </Modal>
    </div>
  );
}
