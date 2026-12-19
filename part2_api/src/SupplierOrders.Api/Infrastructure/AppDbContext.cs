using Microsoft.EntityFrameworkCore;
using SupplierOrders.Api.Domain;

namespace SupplierOrders.Api.Infrastructure;

public sealed class AppDbContext(DbContextOptions<AppDbContext> options) : DbContext(options)
{
    public DbSet<Supplier> Suppliers => Set<Supplier>();
    public DbSet<Order> Orders => Set<Order>();

    protected override void OnModelCreating(ModelBuilder modelBuilder)
    {
        modelBuilder.Entity<Supplier>(supplier =>
        {
            supplier.ToTable("suppliers");
            supplier.Property(s => s.Id).ValueGeneratedNever();
            supplier.Property(s => s.Name).IsRequired();
        });

        modelBuilder.Entity<Order>(order =>
        {
            order.ToTable("orders");
            order.Property(o => o.Id).ValueGeneratedNever();
            order.Property(o => o.Status).HasConversion(
                status => status.ToString().ToLowerInvariant(),
                value => Enum.Parse<OrderStatus>(value, true))
                // UPDATE ... WHERE Status = <value we read>: a concurrent change makes the update fail.
                .IsConcurrencyToken();
            order.HasOne(o => o.Supplier).WithMany().HasForeignKey(o => o.SupplierId);
            order.HasIndex(o => new { o.Status, o.SupplierId });
        });
    }
}
