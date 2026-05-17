import { create } from "zustand";

import type { ChatMessage, College, UserProfile } from "@/types";

type ComparisonSlice = {
  comparisonCollegeIds: string[];
  addCollegeToComparison: (collegeId: string) => void;
  removeCollegeFromComparison: (collegeId: string) => void;
  clearComparison: () => void;
};

type ChatSlice = {
  chatDraft: string;
  chatHistory: ChatMessage[];
  setChatDraft: (value: string) => void;
  pushChatMessage: (message: ChatMessage) => void;
};

type UserSlice = {
  activeUser: UserProfile | null;
  seedBridges: College[];
  setActiveUser: (user: UserProfile | null) => void;
  cacheBridgeResults: (colleges: College[]) => void;
};

type AppStore = ComparisonSlice & ChatSlice & UserSlice;

export const useAppStore = create<AppStore>((set) => ({
  comparisonCollegeIds: [],
  addCollegeToComparison: (collegeId) =>
    set((state) =>
      state.comparisonCollegeIds.includes(collegeId)
        ? state
        : { comparisonCollegeIds: [...state.comparisonCollegeIds, collegeId] },
    ),
  removeCollegeFromComparison: (collegeId) =>
    set((state) => ({
      comparisonCollegeIds: state.comparisonCollegeIds.filter((id) => id !== collegeId),
    })),
  clearComparison: () => set({ comparisonCollegeIds: [] }),

  chatDraft: "",
  chatHistory: [],
  setChatDraft: (value) => set({ chatDraft: value }),
  pushChatMessage: (message) =>
    set((state) => ({
      chatHistory: [...state.chatHistory, message],
    })),

  activeUser: null,
  seedBridges: [],
  setActiveUser: (user) => set({ activeUser: user }),
  cacheBridgeResults: (colleges) => set({ seedBridges: colleges }),
}));
