import { buildSchema, graphql } from "graphql";
import type { LabStore } from "./store.ts";

export const schema = buildSchema(`
  type Device { id: ID!, sequence: Int!, at: String!, status: String!, temperature: Float! }
  type Run { id: ID!, device: ID!, protocol: ID!, state: String!, createdAt: String! }
  type Query { devices: [Device!]!, runs: [Run!]!, auditCount: Int! }
  type Mutation { startRun(id: ID!, device: ID!, protocol: ID!): Run! }
`);

export function execute(store: LabStore, query: string, variables: Record<string, unknown> = {}) {
  return graphql({ schema, source: query, variableValues: variables, rootValue: {
    devices: () => store.devices(), runs: () => store.runs(), auditCount: () => store.auditCount(),
    startRun: ({id,device,protocol}:{id:string;device:string;protocol:string}) => store.start(id,device,protocol),
  } });
}
