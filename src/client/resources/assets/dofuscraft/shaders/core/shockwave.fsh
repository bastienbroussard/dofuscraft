#version 330
#extension GL_ARB_separate_shader_objects : require

// copy of the rendered world
uniform sampler2D InSampler;

// ring, in screen coordinates: Center in 0..1, Radius and Thickness in screen heights; Strength: largest offset of the
// image, in screen heights; AspectRatio: screen width / height
layout(std140) uniform Shockwave {
    vec2 Center;
    float Radius;
    float Thickness;
    float Strength;
    float AspectRatio;
};

// from core/screenquad, the triangle covering the screen
layout(location = 0) in vec2 texCoord;

layout(location = 0) out vec4 fragColor;

void main() {
    vec2 delta = texCoord - Center;
    delta.x *= AspectRatio;
    float dist = length(delta);
    // 0 in the middle of the ring, -1 and 1 on its inner and outer edges
    float ring = (dist - Radius) / Thickness;

    if (abs(ring) >= 1.0 || dist < 0.00001) {
        fragColor = vec4(texture(InSampler, texCoord).rgb, 1.0);
        return;
    }

    // strongest in the middle of the ring, nothing on its edges
    float profile = 1.0 - ring * ring;
    profile *= profile;

    // sampling closer to the center magnifies what is behind the ring, like hot air
    vec2 offset = delta / dist * Strength * profile;
    offset.x /= AspectRatio;

    // a little chromatic aberration on the ring
    float red = texture(InSampler, texCoord - offset * 1.25).r;
    float green = texture(InSampler, texCoord - offset).g;
    float blue = texture(InSampler, texCoord - offset * 0.75).b;
    fragColor = vec4(red, green, blue, 1.0);
}
