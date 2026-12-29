# Claver and Maestro

[Projects](../README.md) · [Source register](sources.md) · [Reproduce the routing check](review.md)

**The shortest useful demonstration is a single addressed message.** The code already contains a compose form, queue publisher, WebSocket consumer and GTK routing path. The local success notification, the transport envelope and the unfinished inbox are three independent gaps.

## Trace one message

```mermaid
flowchart LR
    A[Flutter compose] --> B[Local list and snackbar]
    B -. missing send .-> C[Dispatch router]
    C --> D[Queue named by recipient]
    D --> E[Node WebSocket]
    E --> F[Board connector]
    F --> G[GTK router]
    G -. missing messages branch .-> H[Inbox]
```

1. **Compose.** [Message.dart](https://github.com/mccolm-robotics/Claver-Mobile-App/blob/ba50a003359be61ae673f3e1093e6f76bf8a3174/lib/Message.dart) reads mock HTTP data. [MessageCompose](https://github.com/mccolm-robotics/Claver-Mobile-App/blob/ba50a003359be61ae673f3e1093e6f76bf8a3174/lib/MessageCompose.dart#L73-L75) returns subject and body. [ComposeButton](https://github.com/mccolm-robotics/Claver-Mobile-App/blob/ba50a003359be61ae673f3e1093e6f76bf8a3174/lib/ComposeButton.dart#L18-L32) adds the result to the current list and displays success. There is no Dispatch acknowledgement on this path.
2. **Route.** For `channel_type=deliver`, the [Dispatch router](https://github.com/mccolm-robotics/Claver-Dispatch/blob/84ce0b4b65862c48c892759d66506be9990d4449/server/messages/Router.py#L19-L32) takes the recipient out of the body. The [bus](https://github.com/mccolm-robotics/Claver-Dispatch/blob/84ce0b4b65862c48c892759d66506be9990d4449/server/messages/Bus.py) uses it as a routing key. The [server node](https://github.com/mccolm-robotics/Claver-Dispatch/blob/84ce0b4b65862c48c892759d66506be9990d4449/server/connections/Node.py#L98-L129) declares a queue named by its UUID. For endpoint `client` it forwards the entire envelope.
3. **Display.** [NodeConnector](https://github.com/mccolm-robotics/ClaverMessageBoard/blob/a63f338c4ee791f9dbf9c2791d1dc8e6326d32f2/NodeConnector.py#L297-L301) decodes the JSON. [ClaverMessageBoard](https://github.com/mccolm-robotics/ClaverMessageBoard/blob/a63f338c4ee791f9dbf9c2791d1dc8e6326d32f2/ClaverMessageBoard.py#L97-L105) handles directives specially and sends other objects through [GuiManager](https://github.com/mccolm-robotics/ClaverMessageBoard/blob/a63f338c4ee791f9dbf9c2791d1dc8e6326d32f2/interface/gui/GuiManager.py#L157-L159). The [board router](https://github.com/mccolm-robotics/ClaverMessageBoard/blob/a63f338c4ee791f9dbf9c2791d1dc8e6326d32f2/interface/system/Router.py) expects `type` at the top level. Only system and doodle are active. The [messages panel](https://github.com/mccolm-robotics/ClaverMessageBoard/blob/a63f338c4ee791f9dbf9c2791d1dc8e6326d32f2/interface/messages/MessagesManager.py) has a label and button.

### Reproduced boundary

The [host test](../tools/verify.py) uses the selected original methods, a mocked queue, a recording WebSocket and an immediate GUI callback. A synthetic `board-01` stands in for a real device UUID. The router selected the expected destination.

| Input to the board | System handler calls | Meaning |
|---|---:|---|
| `{"endpoint":"client","message":{"type":"system","value":"sample"}}` | 0 | The forwarded envelope has no outer type. |
| `{"type":"system","value":"sample"}` | 1 | The same inner payload reaches the handler. |
| `{"type":"messages","value":"sample"}` | 0 | Unwrapping alone cannot implement an inbox. |

The last row counts calls to the instrumented system handler. The absence of an active inbox branch is a separate code observation. No live broker, login, database transaction, rendering or mobile build was tested.

## Keep the seven components distinct

| Component | Evidence | Engineering implication |
|---|---|---|
| Mobile App | [Flutter manifest](https://github.com/mccolm-robotics/Claver-Mobile-App/blob/ba50a003359be61ae673f3e1093e6f76bf8a3174/pubspec.yaml) lists Dart ≥2.7 and <3.0. The [wiki roadmap](https://github.com/mccolm-robotics/Claver-Mobile-App/wiki/Project-Roadmap) describes 0.0.1 while the manifest says 1.0.0+1. | Identify a build by commit. Wiki HEAD was `8f6c94f7f5430f4f112e7b59445f111c549a04c5`. |
| Dispatch | [Server](https://github.com/mccolm-robotics/Claver-Dispatch/blob/84ce0b4b65862c48c892759d66506be9990d4449/server/ClaverDispatch.py) uses WebSockets. [Database code](https://github.com/mccolm-robotics/Claver-Dispatch/blob/84ce0b4b65862c48c892759d66506be9990d4449/server/database/DBConnection.py) imports `aiomysql`. [Requirements](https://github.com/mccolm-robotics/Claver-Dispatch/blob/84ce0b4b65862c48c892759d66506be9990d4449/requirements.txt) list `mysql-connector` and `aio-pika` but omit `aiomysql`. | Recreate the environment in isolation and supply fresh local configuration. Keep historical keys and certificates out of deployments. |
| MessageBoard | [Pi 4 and 1080p GTK target](https://github.com/mccolm-robotics/ClaverMessageBoard/blob/a63f338c4ee791f9dbf9c2791d1dc8e6326d32f2/README.md), with an asyncio socket thread and GUI handoff. | Verify the intended host and TLS settings. A loopback URI is a development assumption. |
| WebAdmin | [PHP dashboard](https://github.com/mccolm-robotics/ClaverWebAdmin/blob/089931a9a8a5dca9df6bfb5be3c1bbfc40b1579d/gui/content/dashboard/node_admin.php) and [node operations](https://github.com/mccolm-robotics/ClaverWebAdmin/blob/089931a9a8a5dca9df6bfb5be3c1bbfc40b1579d/actions/db/nodes.php) work with `nodes.id`, `node_owner` and `child_of`. | Trace the mapping between an account, database node and Dispatch device UUID. Avoid treating those identifiers as equal. |
| Launcher | [Bootstrap](https://github.com/mccolm-robotics/ClaverLauncher/blob/738788420998dc084bdf219da14b27c1f2eb7e7f/init.py) defaults both repositories to stable. Verified [launcher stable](https://github.com/mccolm-robotics/ClaverLauncher/tree/9b35a7578836ea42572d14c220f5a63601663be7) and [board stable](https://github.com/mccolm-robotics/ClaverMessageBoard/tree/9c15908bac4ab1831366b6039a160b3caa9df23b) differ from the default heads. | Record both exact deployment pins. The test here used the default-branch pins. |
| Node | [Desktop GTK prototype](https://github.com/mccolm-robotics/ClaverNode/blob/8fde6d11145dfc242437ff9fd3a81c612ba86d39/src/ClaverNode.py) and [socket client](https://github.com/mccolm-robotics/ClaverNode/blob/8fde6d11145dfc242437ff9fd3a81c612ba86d39/src/ClaverWebsocket.py) use localhost port 6789. | Distinguish this client from the Dispatch server's Node class and the board connector. |
| AI Assistant | [GTK window](https://github.com/mccolm-robotics/Claver-AI-Assistant/blob/12b31633b4a45709403ed9599c626e63743318c7/Claver/interface/MainWindow.py) loads the [OpenGL canvas](https://github.com/mccolm-robotics/Claver-AI-Assistant/blob/12b31633b4a45709403ed9599c626e63743318c7/Claver/assistant/avatar/renderEngine/GLCanvas.py), which requests OpenGL 4.5. | Verify the graphics target separately from the Pi UI. The avatar renderer establishes no speech model or actuator channel. |

## Proposed integration test

Use two local board identities. Generate a unique message ID at compose time and keep the draft pending. Validate the recipient and supported message type. Translate the client envelope once at the board boundary, preserving existing bare system traffic. Route ordinary messages to a dedicated inbox. Keep directives outside the user message path.

Send a message to board A, replay the same ID, then interrupt delivery of a second one. Pass when A displays the first subject and body exactly once, B displays nothing, the first acknowledgement names the correct ID, and the second draft stays visibly unsent. This is an acceptance target for new work.

## Maestro

[Maestro](https://github.com/mccolm-robotics/Maestro-Interactive-Social-Robot/blob/229dd1313fd269a78d81b6e91e5b6b69cb7a68d9/README.md) has a concept statement and license. The [mobile README](https://github.com/mccolm-robotics/Claver-Mobile-App/blob/ba50a003359be61ae673f3e1093e6f76bf8a3174/README.md) connects that concept to gesture preferences. No joint arrangement, actuator inventory, controller or gesture protocol appears in the reviewed Maestro tree. A future gesture preview can operate on a named animation and a mock target. Physical actuation would require its own mechanical design and control specification.
