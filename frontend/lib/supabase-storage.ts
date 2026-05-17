import { getSupabaseBrowserClient } from "@/lib/supabase";

const PROFILE_PHOTOS_BUCKET = "profile-photos";
const DOCUMENTS_BUCKET = "documents";

function uniquePath(userId: string, file: File): string {
  const ext = file.name.includes(".") ? file.name.split(".").pop() : "bin";
  const token = crypto.randomUUID().slice(0, 12);
  return `${userId}/${token}.${ext}`;
}

export async function uploadProfilePhoto(file: File, userId: string): Promise<string> {
  const supabase = getSupabaseBrowserClient();
  const path = uniquePath(userId, file);
  const { error } = await supabase.storage
    .from(PROFILE_PHOTOS_BUCKET)
    .upload(path, file, { upsert: true, contentType: file.type });
  if (error) {
    throw error;
  }
  const { data } = supabase.storage.from(PROFILE_PHOTOS_BUCKET).getPublicUrl(path);
  return data.publicUrl;
}

export async function uploadDocument(file: File, userId: string): Promise<string> {
  const supabase = getSupabaseBrowserClient();
  const path = uniquePath(userId, file);
  const { error } = await supabase.storage
    .from(DOCUMENTS_BUCKET)
    .upload(path, file, { upsert: true, contentType: file.type });
  if (error) {
    throw error;
  }
  const { data } = supabase.storage.from(DOCUMENTS_BUCKET).getPublicUrl(path);
  return data.publicUrl;
}

export async function deleteFile(bucket: string, path: string): Promise<void> {
  const supabase = getSupabaseBrowserClient();
  const { error } = await supabase.storage.from(bucket).remove([path]);
  if (error) {
    throw error;
  }
}
