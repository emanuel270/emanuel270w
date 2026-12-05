#include <jni.h>

#include <algorithm>
#include <cstdint>
#include <limits>
#include <string>
#include <vector>

#include "seedfinder_bridge.h"

namespace {

void throw_java(JNIEnv* env, const char* message)
{
    jclass exception = env->FindClass("java/lang/IllegalArgumentException");
    if (exception)
        env->ThrowNew(exception, message);
}

std::string java_string(JNIEnv* env, jstring value)
{
    if (!value)
        return {};
    const char* chars = env->GetStringUTFChars(value, nullptr);
    if (!chars)
        return {};
    std::string result(chars);
    env->ReleaseStringUTFChars(value, chars);
    return result;
}

std::vector<int32_t> java_ints(JNIEnv* env, jintArray input)
{
    if (!input)
        return {};
    const jsize length = env->GetArrayLength(input);
    std::vector<int32_t> result(static_cast<size_t>(length));
    if (length)
        env->GetIntArrayRegion(input, 0, length, reinterpret_cast<jint*>(result.data()));
    return result;
}

} // namespace

extern "C" JNIEXPORT jlongArray JNICALL
Java_org_bedrockseed2d_MainActivity_nativeScan(
    JNIEnv* env,
    jobject,
    jlong first_seed,
    jint count,
    jint center_x,
    jint center_z,
    jint radius,
    jint biome_scale,
    jstring version,
    jintArray biome_ids,
    jintArray structure_ids)
{
    if (count < 1 || count > 100000 || radius < 1 || radius > 4096) {
        throw_java(env, "Usa de 1 a 100.000 seeds y un radio de 1 a 4.096 bloques.");
        return nullptr;
    }
    const std::string version_name = java_string(env, version);
    const auto biomes = java_ints(env, biome_ids);
    const auto structures = java_ints(env, structure_ids);
    std::vector<SeedfinderMatch> batch_matches;
    std::vector<jlong> packed;
    const size_t records_per_seed = std::max<size_t>(1, structures.size());
    const size_t max_records = static_cast<size_t>(count) * records_per_seed;
    if (max_records > static_cast<size_t>(std::numeric_limits<jsize>::max()) / 5) {
        throw_java(env, "El resultado es demasiado grande para mostrarse en Android.");
        return nullptr;
    }
    packed.reserve(std::min<size_t>(max_records, 100000) * 5);

    for (uint32_t offset = 0; offset < static_cast<uint32_t>(count);) {
        const uint32_t batch_count = std::min<uint32_t>(10000, count - offset);
        const size_t capacity = static_cast<size_t>(batch_count) * records_per_seed;
        batch_matches.resize(capacity);
        uint32_t batch_checked = 0;
        const int32_t result_count = seedfinder_scan(
            static_cast<uint64_t>(first_seed) + offset,
            batch_count,
            version_name.c_str(),
            center_x,
            center_z,
            radius,
            biome_scale,
            biomes.empty() ? nullptr : biomes.data(),
            static_cast<int32_t>(biomes.size()),
            structures.empty() ? nullptr : structures.data(),
            static_cast<int32_t>(structures.size()),
            batch_matches.data(),
            static_cast<uint32_t>(capacity),
            &batch_checked);
        if (result_count < 0 || batch_checked != batch_count) {
            throw_java(env, "El motor nativo no pudo completar la búsqueda.");
            return nullptr;
        }
        for (int32_t index = 0; index < result_count; ++index) {
            const auto& match = batch_matches[static_cast<size_t>(index)];
            packed.push_back(static_cast<jlong>(match.seed));
            packed.push_back(match.biome_id);
            packed.push_back(match.structure_id);
            packed.push_back(match.structure_x);
            packed.push_back(match.structure_z);
        }
        offset += batch_count;
    }

    jlongArray result = env->NewLongArray(static_cast<jsize>(packed.size()));
    if (result && !packed.empty())
        env->SetLongArrayRegion(result, 0, static_cast<jsize>(packed.size()), packed.data());
    return result;
}

extern "C" JNIEXPORT jintArray JNICALL
Java_org_bedrockseed2d_MainActivity_nativeBiomeMap(
    JNIEnv* env,
    jobject,
    jlong seed,
    jstring version,
    jint center_x,
    jint center_z,
    jint radius,
    jint resolution)
{
    if (resolution < 16 || resolution > 256 || radius < 1 || radius > 4096) {
        throw_java(env, "Resolución o radio fuera de rango.");
        return nullptr;
    }
    const size_t cell_count = static_cast<size_t>(resolution) * resolution;
    std::vector<int32_t> biomes(cell_count);
    const std::string version_name = java_string(env, version);
    if (seedfinder_generate_biome_map(
            static_cast<uint64_t>(seed),
            version_name.c_str(),
            center_x,
            center_z,
            radius,
            resolution,
            biomes.data()) != 0) {
        throw_java(env, "No se pudo generar el mapa para esa versión.");
        return nullptr;
    }
    jintArray result = env->NewIntArray(static_cast<jsize>(cell_count));
    if (result)
        env->SetIntArrayRegion(
            result, 0, static_cast<jsize>(cell_count),
            reinterpret_cast<const jint*>(biomes.data()));
    return result;
}
