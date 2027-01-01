import client from "./client";

export const KINDS = {
  functional: { label: "Functional", codeExample: "FR-01" },
  non_functional: { label: "Non-functional", codeExample: "NFR-01" },
};

const data = (request) => request.then((response) => response.data);

export const listProjects = () => data(client.get("projects/"));
export const getProject = (id) => data(client.get(`projects/${id}/`));
export const createProject = (values) => data(client.post("projects/", values));
export const updateProject = (id, values) => data(client.patch(`projects/${id}/`, values));
export const deleteProject = (id) => data(client.delete(`projects/${id}/`));

// Writing a whole document can take the AI a few minutes. The server gives up after 5.
const AI_TIMEOUT = { timeout: 320_000 };
export const generateProject = (values) =>
  data(client.post("projects/generate/", values, AI_TIMEOUT));

export const getQuality = (id) => data(client.get(`projects/${id}/quality/`));
export const getActivity = (id, page) =>
  data(client.get(`projects/${id}/activity/`, { params: { page } }));
export const exportCsv = (id) =>
  data(client.get(`projects/${id}/export/`, { responseType: "blob" }));
export const setStatuses = (id, ids, status) =>
  data(client.post(`projects/${id}/bulk-status/`, { ids, status }));

export const createRequirement = (values) => data(client.post("requirements/", values));
export const updateRequirement = (id, values) => data(client.patch(`requirements/${id}/`, values));
export const deleteRequirement = (id) => data(client.delete(`requirements/${id}/`));

export const listComments = (requirementId) =>
  data(client.get(`requirements/${requirementId}/comments/`));
export const addComment = (requirementId, text) =>
  data(client.post(`requirements/${requirementId}/comments/`, { text }));
export const deleteComment = (requirementId, id) =>
  data(client.delete(`requirements/${requirementId}/comments/${id}/`));

export const listVersions = (id) => data(client.get(`projects/${id}/versions/`));
export const saveVersion = (id, note) => data(client.post(`projects/${id}/versions/`, { note }));
export const getVersion = (id, versionId) =>
  data(client.get(`projects/${id}/versions/${versionId}/`));
export const compareVersion = (id, versionId) =>
  data(client.get(`projects/${id}/versions/${versionId}/compare/`));

export const getDesign = (id) => data(client.get(`projects/${id}/design/`));
export const createDesign = (id) =>
  data(client.post(`projects/${id}/design/`, null, AI_TIMEOUT));
export const updateTables = (id, tables) =>
  data(client.patch(`projects/${id}/design/`, { tables }));

export const listMembers = (id) => data(client.get(`projects/${id}/members/`));
export const addMember = (id, values) => data(client.post(`projects/${id}/members/`, values));
export const updateMember = (id, memberId, role) =>
  data(client.patch(`projects/${id}/members/${memberId}/`, { role }));
export const removeMember = (id, memberId) =>
  data(client.delete(`projects/${id}/members/${memberId}/`));
